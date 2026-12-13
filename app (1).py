"""Meeting Room Booking System - Tkinter GUI + SQL Server (pyodbc).

Screens: Dashboard, Users, Meeting Rooms, Meetings, Bookings, Participants,
Report Log (generic CRUD screens) and Analytics Reports.

INSERT goes through your stored procedures (INSERT_SP below: sp_AddUser, sp_AddRoom, sp_AddMeeting,
sp_BookRoom, sp_AddParticipant, sp_AddReport). Status changes use sp_UpdateMeetingStatus, sp_CancelBooking
and sp_UpdateAttendance. Other updates / deletes are plain UPDATE / DELETE statements.
Your 10 functions + sp_GetMeetingDetails are available on the "Functions" screen.
"""
from __future__ import annotations

import configparser
import csv
import hashlib
import re
import tkinter as tk
from dataclasses import dataclass, field
from datetime import date, time as time_value
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

try:
    import pyodbc
except ImportError:
    pyodbc = None

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.ini"
PAGE_SIZE = 25
MASK = "********"

# Tables shown as modules (button order on the main screen)
MODULES = ["Users", "MeetingRooms", "Meetings", "Bookings", "Participants", "Reports"]

DISPLAY = {
    "Users": "Users",
    "MeetingRooms": "Meeting Rooms",
    "Meetings": "Meetings",
    "Bookings": "Bookings",
    "Participants": "Participants",
    "Reports": "Report Log",
}

# table -> (stored procedure, {procedure parameter: table column}).
# Columns the procedure does not accept (phone, status, booking_date ...) are saved by a follow-up
# UPDATE inside the same transaction, so a failure rolls everything back.
INSERT_SP = {
    "Users": ("sp_AddUser", {"username": "username", "password": "password_hash", "email": "email",
                             "role": "role", "first": "first_name", "last": "last_name"}),
    "MeetingRooms": ("sp_AddRoom", {"name": "room_name", "type": "room_type", "capacity": "capacity",
                                    "location": "location"}),
    "Meetings": ("sp_AddMeeting", {"title": "meeting_title", "purpose": "purpose", "date": "meeting_date",
                                   "start": "start_time", "end": "end_time", "organizer": "organized_by"}),
    "Bookings": ("sp_BookRoom", {"meeting": "meeting_id", "room": "room_id", "user": "booked_by"}),
    "Participants": ("sp_AddParticipant", {"meeting": "meeting_id", "user": "user_id"}),
    "Reports": ("sp_AddReport", {"type": "report_type", "user": "generated_by"}),
}

# Columns that cannot be edited on update (change them by cancelling and creating a new record)
LOCKED_ON_UPDATE = {"Bookings": ["meeting_id", "room_id"]}

# Columns with a fixed list of values (match the CHECK constraints)
CHOICES = {
    ("Users", "role"): ["Admin", "Manager", "Employee"],
    ("MeetingRooms", "room_type"): ["Conference", "Boardroom", "Huddle", "Training", "Seminar"],
    ("MeetingRooms", "status"): ["Available", "Occupied", "Maintenance"],
    ("Meetings", "status"): ["Scheduled", "Completed", "Cancelled"],
    ("Bookings", "booking_status"): ["Pending", "Confirmed", "Cancelled"],
    ("Participants", "attendance_status"): ["Invited", "Accepted", "Declined", "Present", "Absent"],
}

# Text shown in foreign-key dropdowns
LABEL_COLUMNS = {
    "Users": ["first_name", "last_name"],
    "MeetingRooms": ["room_name"],
    "Meetings": ["meeting_title"],
}

# Analytics reports (plain SELECTs). {s} = schema
REPORTS = {
    "Booking Details": """
        SELECT b.booking_id, m.meeting_title, m.meeting_date, m.start_time, m.end_time,
               r.room_name, r.location, CONCAT(u.first_name,' ',u.last_name) AS booked_by, b.booking_status
        FROM {s}.[Bookings] b
        JOIN {s}.[Meetings] m ON m.meeting_id=b.meeting_id
        JOIN {s}.[MeetingRooms] r ON r.room_id=b.room_id
        JOIN {s}.[Users] u ON u.user_id=b.booked_by
        ORDER BY m.meeting_date, m.start_time""",
    "Room Utilization": """
        SELECT r.room_name, r.room_type, r.capacity, r.status,
               COUNT(b.booking_id) AS total_bookings,
               CAST(COALESCE(SUM(DATEDIFF(MINUTE,m.start_time,m.end_time)),0)/60.0 AS DECIMAL(8,2)) AS hours_booked
        FROM {s}.[MeetingRooms] r
        LEFT JOIN {s}.[Bookings] b ON b.room_id=r.room_id AND b.booking_status<>'Cancelled'
        LEFT JOIN {s}.[Meetings] m ON m.meeting_id=b.meeting_id
        GROUP BY r.room_name, r.room_type, r.capacity, r.status
        ORDER BY total_bookings DESC, r.room_name""",
    "Attendance Summary": """
        SELECT m.meeting_id, m.meeting_title, m.meeting_date, COUNT(*) AS participants,
               SUM(CASE WHEN p.attendance_status='Present' THEN 1 ELSE 0 END) AS present,
               SUM(CASE WHEN p.attendance_status='Absent' THEN 1 ELSE 0 END) AS absent,
               SUM(CASE WHEN p.attendance_status='Accepted' THEN 1 ELSE 0 END) AS accepted,
               SUM(CASE WHEN p.attendance_status='Declined' THEN 1 ELSE 0 END) AS declined
        FROM {s}.[Meetings] m JOIN {s}.[Participants] p ON p.meeting_id=m.meeting_id
        GROUP BY m.meeting_id, m.meeting_title, m.meeting_date
        ORDER BY m.meeting_date""",
    "Cancelled Bookings": """
        SELECT b.booking_id, m.meeting_title, m.meeting_date, r.room_name,
               CONCAT(u.first_name,' ',u.last_name) AS booked_by
        FROM {s}.[Bookings] b
        JOIN {s}.[Meetings] m ON m.meeting_id=b.meeting_id
        JOIN {s}.[MeetingRooms] r ON r.room_id=b.room_id
        JOIN {s}.[Users] u ON u.user_id=b.booked_by
        WHERE b.booking_status='Cancelled' OR m.status='Cancelled'
        ORDER BY m.meeting_date""",
    "Department Usage": """
        SELECT COALESCE(u.department,'(none)') AS department, COUNT(m.meeting_id) AS meetings_organized
        FROM {s}.[Users] u LEFT JOIN {s}.[Meetings] m ON m.organized_by=u.user_id
        GROUP BY u.department ORDER BY meetings_organized DESC""",
}


# Functions screen: name -> (SQL, parameter label, parameter type). {s} = schema
FUNCTIONS = {
    "fn_MeetingDuration": ("SELECT {s}.[fn_MeetingDuration](?) AS duration_minutes", "meeting_id", "int"),
    "fn_ParticipantCount": ("SELECT {s}.[fn_ParticipantCount](?) AS participant_count", "meeting_id", "int"),
    "fn_UserBookings": ("SELECT {s}.[fn_UserBookings](?) AS total_bookings", "user_id", "int"),
    "fn_RoomStatus": ("SELECT {s}.[fn_RoomStatus](?) AS room_status", "room_id", "int"),
    "fn_UserMeetings": ("SELECT * FROM {s}.[fn_UserMeetings](?)", "user_id", "int"),
    "fn_AvailableRooms": ("SELECT * FROM {s}.[fn_AvailableRooms]()", None, None),
    "fn_MeetingParticipants": ("SELECT * FROM {s}.[fn_MeetingParticipants](?)", "meeting_id", "int"),
    "fn_BookingDetails": ("SELECT * FROM {s}.[fn_BookingDetails](?)", "user_id", "int"),
    "fn_MeetingSummary": ("SELECT * FROM {s}.[fn_MeetingSummary](?)", "date (YYYY-MM-DD)", "date"),
    "fn_RoomHistory": ("SELECT * FROM {s}.[fn_RoomHistory](?)", "room_id", "int"),
    "sp_GetMeetingDetails (procedure)": ("SET NOCOUNT ON; EXEC {s}.[sp_GetMeetingDetails] ?", "meeting_id", "int"),
}


@dataclass
class Column:
    name: str
    sql_type: str
    length: int
    nullable: bool
    identity: bool
    computed: bool
    primary: bool = False
    default_sql: str | None = None
    fk_table: str | None = None
    fk_column: str | None = None


@dataclass
class Table:
    schema: str
    name: str
    columns: list[Column] = field(default_factory=list)

    @property
    def qname(self) -> str:
        return f"{quote(self.schema)}.{quote(self.name)}"

    @property
    def keys(self) -> list[Column]:
        return [c for c in self.columns if c.primary]


def quote(name: str) -> str:
    return "[" + name.replace("]", "]]") + "]"


def friendly_error(exc: Exception) -> str:
    """Return just the message that SQL Server (THROW / RAISERROR) produced."""
    text = " ".join(str(a) for a in exc.args[1:]) if len(exc.args) > 1 else str(exc)
    if "[SQL Server]" in text:
        text = text.split("[SQL Server]")[-1]
    text = re.sub(r"\s*\(\d+\)\s*(\(SQL\w+\))?\s*$", "", text.strip())
    if "REFERENCE constraint" in text:
        return "Cannot delete: this record is used by other records (meetings, bookings, reports ...)."
    if "UNIQUE KEY constraint" in text or "duplicate key" in text.lower():
        return "A record with the same unique value (username, email, phone, room name ...) already exists."
    if "CHECK constraint" in text:
        return "A value is not allowed by the table rules (check role/status/capacity/time)."
    return text or str(exc)


def cast_key(col: Column, raw: Any) -> Any:
    if col.sql_type in ("int", "smallint", "tinyint", "bigint"):
        return int(raw)
    return raw


class Database:
    def __init__(self) -> None:
        if pyodbc is None:
            raise RuntimeError("pyodbc is not installed. Run: pip install pyodbc")
        cfg = configparser.ConfigParser()
        if not CONFIG_PATH.exists():
            raise FileNotFoundError(f"Missing {CONFIG_PATH}")
        cfg.read(CONFIG_PATH, encoding="utf-8")
        self.server = cfg.get("database", "server")
        self.database = cfg.get("database", "database")
        self.schema = cfg.get("database", "schema", fallback="dbo")
        self.driver = cfg.get("database", "driver", fallback="ODBC Driver 17 for SQL Server")
        user = cfg.get("database", "user", fallback="").strip()
        password = cfg.get("database", "password", fallback="")
        auth = f"UID={user};PWD={password};" if user else "Trusted_Connection=yes;"
        self.connection_string = (
            f"DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};"
            f"{auth}Encrypt=yes;TrustServerCertificate=yes;"
        )

    def connect(self):
        return pyodbc.connect(self.connection_string, timeout=8, autocommit=False)

    def q(self, table: str) -> str:
        return f"{quote(self.schema)}.{quote(table)}"

    # ---------- metadata ----------
    def inspect(self) -> dict[str, Table]:
        with self.connect() as connection:
            rows = connection.cursor().execute("""
                SELECT s.name, t.name, c.name, ty.name, c.max_length, c.is_nullable, c.is_identity, c.is_computed,
                       CASE WHEN pkcol.column_id IS NULL THEN 0 ELSE 1 END,
                       rt.name, rc.name, dc.definition
                FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id
                JOIN sys.columns c ON c.object_id=t.object_id
                JOIN sys.types ty ON ty.user_type_id=c.user_type_id
                LEFT JOIN sys.indexes pk ON pk.object_id=t.object_id AND pk.is_primary_key=1
                LEFT JOIN sys.index_columns pkcol ON pkcol.object_id=pk.object_id AND pkcol.index_id=pk.index_id
                     AND pkcol.column_id=c.column_id
                LEFT JOIN sys.foreign_key_columns fkc ON fkc.parent_object_id=t.object_id AND fkc.parent_column_id=c.column_id
                LEFT JOIN sys.tables rt ON rt.object_id=fkc.referenced_object_id
                LEFT JOIN sys.columns rc ON rc.object_id=rt.object_id AND rc.column_id=fkc.referenced_column_id
                LEFT JOIN sys.default_constraints dc ON dc.object_id=c.default_object_id
                WHERE s.name=?
                ORDER BY t.name, c.column_id
            """, self.schema).fetchall()
        tables: dict[str, Table] = {}
        for r in rows:
            if r[1] not in MODULES:
                continue
            table = tables.setdefault(r[1], Table(r[0], r[1]))
            if any(c.name == r[2] for c in table.columns):
                continue
            table.columns.append(Column(name=r[2], sql_type=r[3].lower(), length=r[4], nullable=bool(r[5]),
                                        identity=bool(r[6]), computed=bool(r[7]), primary=bool(r[8]),
                                        fk_table=r[9], fk_column=r[10], default_sql=r[11]))
        return tables

    def test(self) -> str:
        with self.connect() as c:
            return c.cursor().execute("SELECT CONVERT(nvarchar(128),@@SERVERNAME)+N' / '+DB_NAME()").fetchval()

    def dashboard(self) -> dict[str, int]:
        with self.connect() as c:
            cur = c.cursor()
            row = cur.execute(f"""
                SELECT (SELECT COUNT(*) FROM {self.q('Users')}) Users,
                       (SELECT COUNT(*) FROM {self.q('MeetingRooms')} WHERE status='Available') AvailableRooms,
                       (SELECT COUNT(*) FROM {self.q('Meetings')} WHERE status='Scheduled') ScheduledMeetings,
                       (SELECT COUNT(*) FROM {self.q('Bookings')} WHERE booking_status='Confirmed') ConfirmedBookings,
                       (SELECT COUNT(*) FROM {self.q('Bookings')} WHERE booking_status='Pending') PendingBookings
            """).fetchone()
            return dict(zip([d[0] for d in cur.description], row))

    # ---------- view / search ----------
    def read(self, table: Table, search: str = "", page: int = 1, page_size: int = PAGE_SIZE,
             sort_column: str | None = None, descending: bool = False):
        cols = ",".join(f"'{MASK}' AS {quote(c.name)}" if c.name == "password_hash" else quote(c.name)
                        for c in table.columns)
        where, params = "", []
        if search.strip():
            eligible = [c for c in table.columns if c.name != "password_hash"]
            where = " WHERE (" + " OR ".join(f"CONVERT(nvarchar(4000),{quote(c.name)}) LIKE ?" for c in eligible) + ")"
            params = [f"%{search.strip()}%"] * len(eligible)
        if sort_column in {c.name for c in table.columns}:
            order = f"{quote(sort_column)} {'DESC' if descending else 'ASC'}"
        else:
            order = ",".join(quote(c.name) for c in table.keys) or quote(table.columns[0].name)
        offset = max(0, page - 1) * page_size
        with self.connect() as c:
            cur = c.cursor()
            total = cur.execute(f"SELECT COUNT_BIG(*) FROM {table.qname}{where}", params).fetchval()
            cur.execute(f"SELECT {cols} FROM {table.qname}{where} ORDER BY {order} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                        params + [offset, page_size])
            return [d[0] for d in cur.description], cur.fetchall(), int(total)

    def lookups(self, target: Table, keyname: str) -> list[tuple[Any, str]]:
        labels = LABEL_COLUMNS.get(target.name, [])
        select = ",".join(quote(n) for n in [keyname] + labels)
        with self.connect() as c:
            rows = c.cursor().execute(f"SELECT {select} FROM {target.qname} ORDER BY {quote(keyname)}").fetchall()
        return [(r[0], f"{r[0]} - {' '.join(str(v) for v in r[1:] if v is not None)}".strip(" -")) for r in rows]

    def run_report(self, sql: str):
        with self.connect() as c:
            cur = c.cursor()
            cur.execute(sql.format(s=quote(self.schema)))
            return [d[0] for d in cur.description], cur.fetchall()

    # ---------- INSERT / UPDATE / DELETE ----------
    def _exec_proc(self, cur, proc: str, params: dict[str, Any]) -> None:
        sql = f"SET NOCOUNT ON; EXEC {quote(self.schema)}.{quote(proc)} " + ", ".join(f"@{n}=?" for n in params)
        cur.execute(sql, list(params.values()))

    def insert(self, table: Table, values: dict[str, Any]) -> Any:
        """INSERT through the table's stored procedure, then save the columns the procedure does not take."""
        proc, mapping = INSERT_SP[table.name]
        params = {p: values.get(col) for p, col in mapping.items()}
        mapped = set(mapping.values())
        extras = {c.name: values.get(c.name) for c in table.columns
                  if not c.identity and not c.computed and c.name not in mapped}
        identity = next((c for c in table.columns if c.identity), None)
        sql = f"SET NOCOUNT ON; EXEC {quote(self.schema)}.{quote(proc)} " + ", ".join(f"@{p}=?" for p in params)
        if identity:
            sql += "; SELECT CAST(@@IDENTITY AS INT)"
        with self.connect() as c:
            cur = c.cursor()
            cur.execute(sql, list(params.values()))
            new_id = None
            if identity:
                row = cur.fetchone()
                new_id = row[0] if row else None
            if extras:
                sets = ", ".join(f"{quote(n)}=?" for n in extras)
                if identity:
                    where, where_params = f"{quote(identity.name)}=?", [new_id]
                else:
                    where = " AND ".join(f"{quote(k.name)}=?" for k in table.keys)
                    where_params = [values[k.name] for k in table.keys]
                cur.execute(f"UPDATE {table.qname} SET {sets} WHERE {where}", list(extras.values()) + where_params)
            c.commit()
            return new_id

    def update(self, table: Table, values: dict[str, Any], original: dict[str, Any]) -> None:
        skip = {k.name for k in table.keys} | set(LOCKED_ON_UPDATE.get(table.name, []))
        if values.get("password_hash") is None:  # password left blank = keep the old one
            skip.add("password_hash")
        with self.connect() as c:
            cur = c.cursor()
            if table.name == "Meetings":
                self._exec_proc(cur, "sp_UpdateMeetingStatus", {"id": original["meeting_id"], "status": values["status"]})
                skip.add("status")
            elif table.name == "Bookings" and values["booking_status"] == "Cancelled":
                self._exec_proc(cur, "sp_CancelBooking", {"id": original["booking_id"]})
                skip.add("booking_status")
            elif table.name == "Participants":
                self._exec_proc(cur, "sp_UpdateAttendance", {"meeting": original["meeting_id"], "user": original["user_id"],
                                                             "status": values["attendance_status"]})
                skip.add("attendance_status")
            names = [col.name for col in table.columns if not col.identity and not col.computed and col.name not in skip]
            if names:
                where = " AND ".join(f"{quote(k.name)}=?" for k in table.keys)
                cur.execute(f"UPDATE {table.qname} SET " + ", ".join(f"{quote(n)}=?" for n in names) + f" WHERE {where}",
                            [values.get(n) for n in names] + [original[k.name] for k in table.keys])
            if table.name == "Meetings":  # new date/time must not clash with another booking of the same room
                clash = cur.execute(f"""
                    SELECT 1 FROM {self.q('Bookings')} mine
                    JOIN {self.q('Bookings')} o ON o.room_id=mine.room_id AND o.meeting_id<>mine.meeting_id
                                               AND o.booking_status<>'Cancelled'
                    JOIN {self.q('Meetings')} m ON m.meeting_id=o.meeting_id AND m.status<>'Cancelled'
                    JOIN {self.q('Meetings')} me ON me.meeting_id=mine.meeting_id
                    WHERE mine.meeting_id=? AND mine.booking_status<>'Cancelled' AND me.status<>'Cancelled'
                      AND m.meeting_date=me.meeting_date AND m.start_time<me.end_time AND m.end_time>me.start_time
                """, original["meeting_id"]).fetchone()
                if clash:
                    c.rollback()
                    raise RuntimeError("The room booked for this meeting is already taken at the new date/time.")
            c.commit()

    def delete(self, table: Table, original: dict[str, Any]) -> None:
        where = " AND ".join(f"{quote(k.name)}=?" for k in table.keys)
        with self.connect() as c:
            c.cursor().execute(f"DELETE FROM {table.qname} WHERE {where}", [original[k.name] for k in table.keys])
            c.commit()

    def run_function(self, sql: str, params: list[Any]):
        with self.connect() as c:
            cur = c.cursor()
            cur.execute(sql.format(s=quote(self.schema)), params)
            return [d[0] for d in cur.description], cur.fetchall()


class Manager(tk.Toplevel):
    """Generic CRUD screen: form + search + paging + grid for one table."""

    def __init__(self, app: "App", table: Table, tables: dict[str, Table]):
        super().__init__(app)
        self.app, self.db, self.table, self.tables = app, app.db, table, tables
        self.title(DISPLAY[table.name] + " Management")
        self.transient(app)
        self.grab_set()
        self.geometry("1240x780")
        self.minsize(1000, 640)
        self.original: dict[str, Any] | None = None
        self.original_row: dict[str, Any] = {}
        self.inputs: dict[str, tuple[Column, tk.Widget, list[tuple[Any, str]]]] = {}
        self.defaults: dict[str, str] = {}
        self.page, self.total, self.search_term = 1, 0, ""
        self.sort_column, self.sort_desc = None, False
        self._layout()
        self.refresh()

    # ----- layout -----
    def _layout(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        header = ttk.Frame(self, padding=(12, 10))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Button(header, text="Back", command=self.destroy).pack(side="left")
        ttk.Label(header, text=DISPLAY[self.table.name] + " Management",
                  font=("Segoe UI", 15, "bold")).pack(side="left", padx=18)

        shell = ttk.Frame(self)
        shell.grid(row=1, column=0, sticky="ew", padx=12)
        shell.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(shell, height=210, bg="white", highlightthickness=1, highlightbackground="#aaa")
        self.canvas.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(shell, orient="vertical", command=self.canvas.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.form = ttk.Frame(self.canvas, padding=8)
        window = self.canvas.create_window((0, 0), window=self.form, anchor="nw")
        self.form.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self._make_fields()

        actions = ttk.Frame(self, padding=(12, 8))
        actions.grid(row=2, column=0, sticky="ew")
        self.search = ttk.Entry(actions, width=26)
        self.search.pack(side="left", padx=(0, 6))
        self.search.bind("<Return>", lambda _e: self.search_records())
        for label, command in [("Search", self.search_records), ("View All", self.refresh), ("Save New", self.save_new),
                               ("Update", self.update_record), ("Delete", self.delete_record), ("Clear", self.clear)]:
            ttk.Button(actions, text=label, command=command).pack(side="left", padx=3)
        self.prev_button = ttk.Button(actions, text="Previous", command=self.previous_page)
        self.prev_button.pack(side="left", padx=(12, 3))
        self.page_label = ttk.Label(actions, text="Page 1 of 1")
        self.page_label.pack(side="left", padx=5)
        self.next_button = ttk.Button(actions, text="Next", command=self.next_page)
        self.next_button.pack(side="left", padx=3)

        frame = ttk.Frame(self, padding=(12, 0, 12, 12))
        frame.grid(row=3, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(frame, show="headings", selectmode="browse")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        vs = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        vs.grid(row=0, column=1, sticky="ns")
        hs = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.status = ttk.Label(self, text="Ready", anchor="w", relief="sunken")
        self.status.grid(row=4, column=0, sticky="ew")

    def _make_fields(self):
        for i, col in enumerate(c for c in self.table.columns if not c.computed):
            r, k = divmod(i, 2)
            cell = ttk.Frame(self.form, padding=4)
            cell.grid(row=r, column=k, sticky="ew", padx=4)
            self.form.columnconfigure(k, weight=1)
            hint = " (YYYY-MM-DD)" if col.sql_type == "date" else " (HH:MM)" if col.sql_type == "time" else ""
            required = " *" if not col.nullable and not col.identity else ""
            ttk.Label(cell, text=col.name + hint + required, width=26).pack(side="left", anchor="nw")
            options: list[tuple[Any, str]] = []
            choices = CHOICES.get((self.table.name, col.name))
            if choices:
                widget = ttk.Combobox(cell, state="readonly", width=38, values=choices)
                options = [(v, v) for v in choices]
                if col.default_sql:
                    self.defaults[col.name] = re.sub(r"[()']", "", col.default_sql)
                    widget.set(self.defaults[col.name])
            elif col.fk_table:
                options = self.db.lookups(self.tables[col.fk_table], col.fk_column)
                widget = ttk.Combobox(cell, state="readonly", width=38, values=[l for _k, l in options])
            elif col.identity:
                widget = ttk.Entry(cell, width=40)
                widget.state(["readonly"])
            elif col.name == "password_hash":
                widget = ttk.Entry(cell, width=40, show="•")
            else:
                widget = ttk.Entry(cell, width=40)
            widget.pack(side="left", fill="x", expand=True)
            self.inputs[col.name] = (col, widget, options)

    # ----- paging / sorting -----
    def refresh(self):
        self.search.delete(0, "end")
        self.search_term, self.page = "", 1
        self._query()

    def search_records(self):
        self.search_term, self.page = self.search.get().strip(), 1
        self._query()

    def previous_page(self):
        if self.page > 1:
            self.page -= 1
            self._query()

    def next_page(self):
        if self.page < max(1, (self.total + PAGE_SIZE - 1) // PAGE_SIZE):
            self.page += 1
            self._query()

    def sort_by(self, column: str):
        if self.sort_column == column:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_column, self.sort_desc = column, False
        self.page = 1
        self._query()

    def _query(self):
        try:
            headers, rows, self.total = self.db.read(self.table, self.search_term, self.page, PAGE_SIZE,
                                                     self.sort_column, self.sort_desc)
            pages = max(1, (self.total + PAGE_SIZE - 1) // PAGE_SIZE)
            if self.page > pages:
                self.page = pages
                return self._query()
            self.tree.delete(*self.tree.get_children())
            self.tree["columns"] = headers
            for name in headers:
                self.tree.heading(name, text=name, command=lambda c=name: self.sort_by(c))
                self.tree.column(name, width=130, stretch=True)
            for row in rows:
                self.tree.insert("", "end", values=["" if v is None else str(v) for v in row])
            self.page_label.configure(text=f"Page {self.page} of {pages}  |  {self.total} total")
            self.prev_button.configure(state="normal" if self.page > 1 else "disabled")
            self.next_button.configure(state="normal" if self.page < pages else "disabled")
            self.original = None
            self.status.configure(text=f"Showing {len(rows)} of {self.total} record(s)")
        except Exception as e:
            messagebox.showerror("Database error", friendly_error(e), parent=self)

    # ----- form <-> grid -----
    def selected(self, _event=None):
        item = self.tree.focus()
        if not item:
            return
        row = dict(zip(self.tree["columns"], self.tree.item(item, "values")))
        self.original = {k.name: cast_key(k, row[k.name]) for k in self.table.keys}
        self.original_row = row
        for name, (col, widget, options) in self.inputs.items():
            value = row.get(name, "")
            if isinstance(widget, ttk.Combobox):
                widget.set(next((label for key, label in options if str(key) == str(value)), ""))
            else:
                widget.state(["!readonly"])
                widget.delete(0, "end")
                widget.insert(0, value)
                if col.identity:
                    widget.state(["readonly"])

    def clear(self):
        self.original = None
        for name, (col, widget, _options) in self.inputs.items():
            if isinstance(widget, ttk.Combobox):
                widget.set(self.defaults.get(name, ""))
            else:
                widget.state(["!readonly"])
                widget.delete(0, "end")
                if col.identity:
                    widget.state(["readonly"])

    def values(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        errors: list[str] = []
        for name, (col, widget, options) in self.inputs.items():
            if col.identity:
                continue
            raw = widget.get().strip()

            if name == "password_hash":  # typed as plain text, stored as SHA-256
                if raw in ("", MASK):
                    value = None
                    if self.original is None:
                        errors.append("password is required.")
                elif len(raw) < 6:
                    value = None
                    errors.append("password must be at least 6 characters.")
                else:
                    value = hashlib.sha256(raw.encode("utf-8")).hexdigest()
                result[name] = value
                continue

            value: Any = raw
            if isinstance(widget, ttk.Combobox):
                value = next((key for key, label in options if label == raw), None)
            elif not raw:
                value = None
            elif col.sql_type in ("int", "smallint", "tinyint", "bigint"):
                try:
                    value = int(raw)
                except ValueError:
                    value = None
                    errors.append(f"{name} must be a whole number.")
            elif col.sql_type == "date":
                try:
                    value = date.fromisoformat(raw)
                except ValueError:
                    value = None
                    errors.append(f"{name} must use YYYY-MM-DD.")
            elif col.sql_type == "time":
                try:
                    value = time_value.fromisoformat(raw)
                except ValueError:
                    value = None
                    errors.append(f"{name} must use HH:MM or HH:MM:SS.")

            if value is None and not col.nullable:
                if not any(e.startswith(name) for e in errors):
                    errors.append(f"{name} is required.")
            if raw and col.sql_type in ("varchar", "nvarchar", "char", "nchar") and 0 < col.length < len(raw):
                errors.append(f"{name} must be {col.length} characters or fewer.")
            if raw and "email" in name.lower() and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", raw):
                errors.append(f"{name} must be a valid email address.")
            if raw and "phone" in name.lower() and not re.fullmatch(r"[0-9+()\- ]{7,20}", raw):
                errors.append(f"{name} must contain 7 to 20 digits, spaces or + ( ) - characters.")
            result[name] = value

        if self.table.name == "Meetings":
            s, e = result.get("start_time"), result.get("end_time")
            if s and e and e <= s:
                errors.append("end_time must be later than start_time.")
        if self.table.name == "MeetingRooms":
            cap = result.get("capacity")
            if isinstance(cap, int) and cap <= 0:
                errors.append("capacity must be greater than 0.")
        if errors:
            raise ValueError("\n".join(errors))
        return result

    # ----- actions -----
    def save_new(self):
        try:
            new_id = self.db.insert(self.table, self.values())
            self.refresh()
            self.clear()
            messagebox.showinfo("Saved", f"Record saved successfully{f' (ID {new_id})' if new_id is not None else ''}.",
                                parent=self)
        except ValueError as e:
            messagebox.showwarning("Please fix the following", str(e), parent=self)
        except Exception as e:
            messagebox.showerror("Could not save record", friendly_error(e), parent=self)

    def update_record(self):
        if self.original is None:
            messagebox.showinfo("Select a record", "Select a row before updating.", parent=self)
            return
        try:
            values = self.values()
            locked = [k.name for k in self.table.keys] + LOCKED_ON_UPDATE.get(self.table.name, [])
            for name in locked:
                if name in values and str(values[name]) != str(self.original_row.get(name)):
                    raise ValueError(f"{name} cannot be changed. Delete/cancel this record and create a new one.")
            if (self.table.name == "Bookings" and self.original_row.get("booking_status") == "Cancelled"
                    and values.get("booking_status") != "Cancelled"):
                raise ValueError("A cancelled booking cannot be re-opened. Create a new booking instead.")
            self.db.update(self.table, values, self.original)
            self.refresh()
            self.clear()
            messagebox.showinfo("Updated", "Record updated successfully.", parent=self)
        except ValueError as e:
            messagebox.showwarning("Please fix the following", str(e), parent=self)
        except Exception as e:
            messagebox.showerror("Could not update record", friendly_error(e), parent=self)

    def delete_record(self):
        if self.original is None:
            messagebox.showinfo("Select a record", "Select a row before deleting.", parent=self)
            return
        if not messagebox.askyesno("Confirm delete", f"Delete selected record ({self.original})?",
                                   icon="warning", parent=self):
            return
        try:
            self.db.delete(self.table, self.original)
            self.refresh()
            self.clear()
            messagebox.showinfo("Deleted", "Record deleted successfully.", parent=self)
        except Exception as e:
            messagebox.showerror("Could not delete record", friendly_error(e), parent=self)


class ReportsWindow(tk.Toplevel):
    """Read-only analytics screen with search and CSV export."""

    def __init__(self, app: "App"):
        super().__init__(app)
        self.app = app
        self.title("Analytics Reports")
        self.geometry("1200x700")
        self.minsize(900, 550)
        self.headers: list[str] = []
        self.rows: list[Any] = []
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        header = ttk.Frame(self, padding=12)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="Reports", font=("Segoe UI", 15, "bold")).pack(side="left")
        self.combo = ttk.Combobox(header, state="readonly", width=26, values=list(REPORTS))
        self.combo.current(0)
        self.combo.pack(side="left", padx=(20, 5))
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.load())
        self.find = ttk.Entry(header, width=24)
        self.find.pack(side="left", padx=5)
        self.find.bind("<Return>", lambda _e: self.show())
        ttk.Button(header, text="Search", command=self.show).pack(side="left", padx=3)
        ttk.Button(header, text="Export CSV", command=self.export).pack(side="left", padx=(12, 3))
        ttk.Button(header, text="Back", command=self.destroy).pack(side="right")
        frame = ttk.Frame(self, padding=(12, 0, 12, 8))
        frame.grid(row=1, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(frame, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        vs.grid(row=0, column=1, sticky="ns")
        hs = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.status = ttk.Label(self, text="Ready", anchor="w", relief="sunken")
        self.status.grid(row=2, column=0, sticky="ew")
        self.transient(app)
        self.grab_set()
        self.load()

    def load(self):
        try:
            self.headers, self.rows = self.app.db.run_report(REPORTS[self.combo.get()])
            self.find.delete(0, "end")
            self.show()
        except Exception as e:
            messagebox.showerror("Report error", friendly_error(e), parent=self)

    def filtered(self):
        term = self.find.get().strip().lower()
        return [r for r in self.rows if not term or term in " ".join("" if v is None else str(v) for v in r).lower()]

    def show(self):
        rows = self.filtered()
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = self.headers
        for name in self.headers:
            self.tree.heading(name, text=name)
            self.tree.column(name, width=140, stretch=True)
        for r in rows:
            self.tree.insert("", "end", values=["" if v is None else str(v) for v in r])
        self.status.configure(text=f"{len(rows)} row(s)")

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
                                            initialfile=self.combo.get().replace(" ", "_") + ".csv")
        if not path:
            return
        rows = self.filtered()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(self.headers)
            writer.writerows(rows)
        messagebox.showinfo("Export complete", f"Exported {len(rows)} row(s).", parent=self)


class FunctionsWindow(tk.Toplevel):
    """Runs the SQL functions (and sp_GetMeetingDetails) with a user supplied parameter."""

    def __init__(self, app: "App"):
        super().__init__(app)
        self.app = app
        self.title("SQL Functions")
        self.geometry("1100x640")
        self.minsize(850, 500)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        header = ttk.Frame(self, padding=12)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="Functions", font=("Segoe UI", 15, "bold")).pack(side="left")
        self.combo = ttk.Combobox(header, state="readonly", width=34, values=list(FUNCTIONS))
        self.combo.current(0)
        self.combo.pack(side="left", padx=(20, 8))
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.on_change())
        self.param_label = ttk.Label(header, text="")
        self.param_label.pack(side="left", padx=(0, 4))
        self.param = ttk.Entry(header, width=16)
        self.param.pack(side="left")
        self.param.bind("<Return>", lambda _e: self.run())
        ttk.Button(header, text="Run", command=self.run).pack(side="left", padx=8)
        ttk.Button(header, text="Back", command=self.destroy).pack(side="right")
        frame = ttk.Frame(self, padding=(12, 0, 12, 8))
        frame.grid(row=1, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(frame, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        vs.grid(row=0, column=1, sticky="ns")
        hs = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.status = ttk.Label(self, text="Choose a function, enter the parameter and press Run.", anchor="w",
                                relief="sunken")
        self.status.grid(row=2, column=0, sticky="ew")
        self.transient(app)
        self.grab_set()
        self.on_change()

    def on_change(self):
        _sql, label, _kind = FUNCTIONS[self.combo.get()]
        self.param.delete(0, "end")
        self.param_label.configure(text=(label + ":") if label else "(no parameter)")
        self.param.configure(state="normal" if label else "disabled")
        self.tree.delete(*self.tree.get_children())

    def run(self):
        sql, label, kind = FUNCTIONS[self.combo.get()]
        params: list[Any] = []
        if label:
            raw = self.param.get().strip()
            try:
                params = [int(raw) if kind == "int" else date.fromisoformat(raw)]
            except ValueError:
                messagebox.showwarning("Invalid input", f"{label} must be " +
                                       ("a whole number." if kind == "int" else "a date like 2026-10-05."), parent=self)
                return
        try:
            headers, rows = self.app.db.run_function(sql, params)
        except Exception as e:
            messagebox.showerror("Function error", friendly_error(e), parent=self)
            return
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = headers
        for name in headers:
            self.tree.heading(name, text=name)
            self.tree.column(name, width=150, stretch=True)
        for r in rows:
            self.tree.insert("", "end", values=["" if v is None else str(v) for v in r])
        self.status.configure(text=f"{len(rows)} row(s) returned")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Meeting Room Booking System")
        self.geometry("980x560")
        self.minsize(820, 480)
        self.db = Database()
        self.tables: dict[str, Table] = {}
        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#233849")
        style.configure("Module.TButton", font=("Segoe UI", 11), padding=18)
        root = ttk.Frame(self, padding=18)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)
        head = ttk.Frame(root)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        head.columnconfigure(0, weight=1)
        ttk.Label(head, text="Meeting Room Booking System", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        buttons = ttk.Frame(head)
        buttons.grid(row=0, column=1, sticky="e")
        ttk.Button(buttons, text="Functions", command=lambda: FunctionsWindow(self)).pack(side="left", padx=4)
        ttk.Button(buttons, text="Analytics Reports", command=lambda: ReportsWindow(self)).pack(side="left")
        ttk.Label(head, text="Choose a module to view and manage records.").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.stats = ttk.Frame(root)
        self.stats.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.modules = ttk.Frame(root)
        self.modules.grid(row=2, column=0, sticky="nsew")
        self.status = ttk.Label(root, text="Checking database connection...", anchor="w")
        self.status.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.after(100, self.load_modules)

    def load_modules(self):
        try:
            info = self.db.test()
            self.tables = self.db.inspect()
            missing = [m for m in MODULES if m not in self.tables]
            if missing:
                raise RuntimeError(f"Tables not found in schema [{self.db.schema}]: {', '.join(missing)}")
            for w in self.stats.winfo_children() + self.modules.winfo_children():
                w.destroy()
            counts = self.db.dashboard()
            cards = [("Users", "Users"), ("Available rooms", "AvailableRooms"), ("Scheduled meetings", "ScheduledMeetings"),
                     ("Confirmed bookings", "ConfirmedBookings"), ("Pending bookings", "PendingBookings")]
            for i, (label, key) in enumerate(cards):
                card = ttk.LabelFrame(self.stats, text=label, padding=(12, 6))
                card.grid(row=0, column=i, sticky="ew", padx=3)
                self.stats.columnconfigure(i, weight=1)
                ttk.Label(card, text=f"{counts[key]:,}", font=("Segoe UI", 13, "bold")).pack(anchor="w")
            for i, name in enumerate(MODULES):
                self.modules.columnconfigure(i % 3, weight=1)
                ttk.Button(self.modules, text=DISPLAY[name], style="Module.TButton",
                           command=lambda n=name: self.open_module(n)).grid(row=i // 3, column=i % 3, sticky="ew",
                                                                           padx=8, pady=8)
            self.status.configure(text=f"Connected: {info}", foreground="darkgreen")
        except Exception as e:
            self.status.configure(text="Database connection failed.", foreground="darkred")
            messagebox.showerror("Database connection",
                                 f"Check config.ini, SQL Server service and the ODBC driver.\n\n{friendly_error(e)}",
                                 parent=self)

    def open_module(self, name: str):
        win = Manager(self, self.tables[name], self.tables)
        win.bind("<Destroy>", lambda e: self.load_modules() if e.widget is win else None, add="+")


if __name__ == "__main__":
    try:
        App().mainloop()
    except Exception as exc:
        messagebox.showerror("Startup error", str(exc))
