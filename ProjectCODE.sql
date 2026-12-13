CREATE DATABASE meeting_room_booking;
USE meeting_room_booking;

-- =========================
-- TABLES
-- =========================

CREATE TABLE Users (
    user_id        INT IDENTITY(1,1) PRIMARY KEY,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    email          VARCHAR(100) NOT NULL UNIQUE,
    role           VARCHAR(20)  NOT NULL DEFAULT 'Employee',
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    phone          VARCHAR(20)  UNIQUE,
    department     VARCHAR(50),
    CONSTRAINT chk_users_role CHECK (role IN ('Admin','Manager','Employee'))
);

CREATE TABLE MeetingRooms (
    room_id    INT IDENTITY(1,1) PRIMARY KEY,
    room_name  VARCHAR(50)  NOT NULL UNIQUE,
    room_type  VARCHAR(30)  NOT NULL,
    capacity   INT          NOT NULL,
    location   VARCHAR(100) NOT NULL,
    status     VARCHAR(20)  NOT NULL DEFAULT 'Available',
    CONSTRAINT chk_room_capacity CHECK (capacity > 0),
    CONSTRAINT chk_room_type CHECK (room_type IN ('Conference','Boardroom','Huddle','Training','Seminar')),
    CONSTRAINT chk_room_status CHECK (status IN ('Available','Occupied','Maintenance'))
);

CREATE TABLE Meetings (
    meeting_id     INT IDENTITY(1,1) PRIMARY KEY,
    meeting_title  VARCHAR(100) NOT NULL,
    purpose        VARCHAR(255),
    meeting_date   DATE NOT NULL,
    start_time     TIME NOT NULL,
    end_time       TIME NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'Scheduled',
    organized_by   INT NOT NULL,
    CONSTRAINT chk_meeting_time CHECK (end_time > start_time),
    CONSTRAINT chk_meeting_status CHECK (status IN ('Scheduled','Completed','Cancelled')),
    CONSTRAINT fk_meetings_user FOREIGN KEY (organized_by) REFERENCES Users(user_id)
);

CREATE TABLE Bookings (
    booking_id      INT IDENTITY(1,1) PRIMARY KEY,
    meeting_id      INT NOT NULL UNIQUE,
    room_id         INT NOT NULL,
    booked_by       INT NOT NULL,
    booking_date    DATE NOT NULL,
    booking_status  VARCHAR(20) NOT NULL DEFAULT 'Pending',
    CONSTRAINT chk_booking_status CHECK (booking_status IN ('Pending','Confirmed','Cancelled')),
    CONSTRAINT fk_bookings_meeting FOREIGN KEY (meeting_id) REFERENCES Meetings(meeting_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_bookings_room FOREIGN KEY (room_id) REFERENCES MeetingRooms(room_id),
    CONSTRAINT fk_bookings_user FOREIGN KEY (booked_by) REFERENCES Users(user_id)
);

CREATE TABLE Participants (
    meeting_id         INT NOT NULL,
    user_id            INT NOT NULL,
    attendance_status  VARCHAR(20) NOT NULL DEFAULT 'Invited',
    CONSTRAINT pk_participants PRIMARY KEY (meeting_id, user_id),
    CONSTRAINT chk_attendance CHECK (attendance_status IN ('Invited','Accepted','Declined','Present','Absent')),
    CONSTRAINT fk_part_meeting FOREIGN KEY (meeting_id) REFERENCES Meetings(meeting_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_part_user FOREIGN KEY (user_id) REFERENCES Users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE Reports (
    report_id       INT IDENTITY(1,1) PRIMARY KEY,
    report_type     VARCHAR(50) NOT NULL,
    generated_date  DATE NOT NULL,
    generated_by    INT NOT NULL,
    CONSTRAINT fk_reports_user FOREIGN KEY (generated_by) REFERENCES Users(user_id)
);
GO

-- =========================
-- DATA
-- =========================

INSERT INTO Users (user_id, username, password_hash, email, role, first_name, last_name, phone, department) VALUES
(1,  'ali.khan',      '$2b$10$hash01aliKhan',      'ali.khan@company.pk',      'Admin',    'Ali',     'Khan',     '0300-1000001', 'IT'),
(2,  'sara.ahmed',    '$2b$10$hash02saraAhmed',    'sara.ahmed@company.pk',    'Manager',  'Sara',    'Ahmed',    '0300-1000002', 'HR'),
(3,  'usman.tariq',   '$2b$10$hash03usmanTariq',   'usman.tariq@company.pk',   'Manager',  'Usman',   'Tariq',    '0300-1000003', 'Finance'),
(4,  'ayesha.malik',  '$2b$10$hash04ayeshaMalik',  'ayesha.malik@company.pk',  'Employee', 'Ayesha',  'Malik',    '0300-1000004', 'Marketing'),
(5,  'bilal.hussain', '$2b$10$hash05bilalHussain', 'bilal.hussain@company.pk', 'Employee', 'Bilal',   'Hussain',  '0300-1000005', 'IT'),
(6,  'hina.raza',     '$2b$10$hash06hinaRaza',     'hina.raza@company.pk',     'Employee', 'Hina',    'Raza',     '0300-1000006', 'Sales'),
(7,  'zain.abbas',    '$2b$10$hash07zainAbbas',    'zain.abbas@company.pk',    'Manager',  'Zain',    'Abbas',    '0300-1000007', 'Operations'),
(8,  'noor.fatima',   '$2b$10$hash08noorFatima',   'noor.fatima@company.pk',   'Employee', 'Noor',    'Fatima',   '0300-1000008', 'HR'),
(9,  'hamza.sheikh',  '$2b$10$hash09hamzaSheikh',  'hamza.sheikh@company.pk',  'Employee', 'Hamza',   'Sheikh',   '0300-1000009', 'Finance'),
(10, 'maryam.iqbal',  '$2b$10$hash10maryamIqbal',  'maryam.iqbal@company.pk',  'Employee', 'Maryam',  'Iqbal',    '0300-1000010', 'Legal'),
(11, 'faisal.nadeem', '$2b$10$hash11faisalNadeem', 'faisal.nadeem@company.pk', 'Manager',  'Faisal',  'Nadeem',   '0300-1000011', 'Sales'),
(12, 'iqra.javed',    '$2b$10$hash12iqraJaved',    'iqra.javed@company.pk',    'Employee', 'Iqra',    'Javed',    '0300-1000012', 'Marketing'),
(13, 'kamran.butt',   '$2b$10$hash13kamranButt',   'kamran.butt@company.pk',   'Employee', 'Kamran',  'Butt',     '0300-1000013', 'IT'),
(14, 'sana.yousaf',   '$2b$10$hash14sanaYousaf',   'sana.yousaf@company.pk',   'Employee', 'Sana',    'Yousaf',   '0300-1000014', 'Operations'),
(15, 'rehan.aslam',   '$2b$10$hash15rehanAslam',   'rehan.aslam@company.pk',   'Admin',    'Rehan',   'Aslam',    '0300-1000015', 'IT'),
(16, 'laiba.zafar',   '$2b$10$hash16laibaZafar',   'laiba.zafar@company.pk',   'Employee', 'Laiba',   'Zafar',    '0300-1000016', 'Legal'),
(17, 'danish.mirza',  '$2b$10$hash17danishMirza',  'danish.mirza@company.pk',  'Employee', 'Danish',  'Mirza',    '0300-1000017', 'Finance'),
(18, 'komal.rashid',  '$2b$10$hash18komalRashid',  'komal.rashid@company.pk',  'Manager',  'Komal',   'Rashid',   '0300-1000018', 'Marketing'),
(19, 'talha.mehmood', '$2b$10$hash19talhaMehmood', 'talha.mehmood@company.pk', 'Employee', 'Talha',   'Mehmood',  '0300-1000019', 'Sales'),
(20, 'rabia.saleem',  '$2b$10$hash20rabiaSaleem',  'rabia.saleem@company.pk',  'Employee', 'Rabia',   'Saleem',   '0300-1000020', 'HR');

INSERT INTO MeetingRooms (room_id, room_name, room_type, capacity, location, status) VALUES
(1,  'Margalla Hall',   'Conference', 20, 'Block A, Floor 1', 'Available'),
(2,  'Rawal Room',      'Boardroom',  12, 'Block A, Floor 1', 'Available'),
(3,  'Faisal Huddle',   'Huddle',      4, 'Block A, Floor 2', 'Available'),
(4,  'Shakarparian',    'Conference', 15, 'Block A, Floor 2', 'Available'),
(5,  'Blue Area Room',  'Boardroom',  10, 'Block B, Floor 1', 'Available'),
(6,  'Saidpur Huddle',  'Huddle',      6, 'Block B, Floor 1', 'Occupied'),
(7,  'Murree Hall',     'Seminar',    50, 'Block B, Floor 2', 'Available'),
(8,  'Taxila Room',     'Training',   25, 'Block B, Floor 2', 'Available'),
(9,  'Lok Virsa Room',  'Conference', 18, 'Block C, Floor 1', 'Available'),
(10, 'Pir Sohawa',      'Boardroom',   8, 'Block C, Floor 1', 'Available'),
(11, 'Daman-e-Koh',     'Conference', 16, 'Block C, Floor 2', 'Available'),
(12, 'Lake View',       'Seminar',    40, 'Block C, Floor 2', 'Occupied'),
(13, 'Khanpur Huddle',  'Huddle',      5, 'Block D, Floor 1', 'Available'),
(14, 'Simly Room',      'Training',   30, 'Block D, Floor 1', 'Available'),
(15, 'Fatima Jinnah',   'Boardroom',  14, 'Block D, Floor 2', 'Available'),
(16, 'Rohtas Hall',     'Conference', 22, 'Block D, Floor 2', 'Available'),
(17, 'Islamabad Club',  'Seminar',    60, 'Ground Floor',     'Available'),
(18, 'Nathia Gali',     'Huddle',      4, 'Ground Floor',     'Available'),
(19, 'Kashmir Point',   'Boardroom',  10, 'Mezzanine',        'Available'),
(20, 'Golra Room',      'Training',   20, 'Mezzanine',        'Maintenance');


INSERT INTO Meetings (meeting_id, meeting_title, purpose, meeting_date, start_time, end_time, status, organized_by) VALUES
(1,  'Sprint Planning',         'Plan tasks for the next sprint',        '2026-09-01', '09:00:00', '10:00:00', 'Completed', 1),
(2,  'HR Policy Review',        'Review updated leave policy',           '2026-09-02', '10:00:00', '11:30:00', 'Completed', 2),
(3,  'Quarterly Budget',        'Discuss Q3 budget allocation',          '2026-09-03', '11:00:00', '12:30:00', 'Completed', 3),
(4,  'Marketing Campaign',      'Finalize autumn campaign plan',         '2026-09-07', '14:00:00', '15:00:00', 'Completed', 4),
(5,  'Code Review Session',     'Review pull requests as a team',        '2026-09-08', '09:30:00', '10:30:00', 'Completed', 5),
(6,  'Sales Strategy',          'Set monthly sales targets',             '2026-09-09', '13:00:00', '14:30:00', 'Completed', 6),
(7,  'Operations Sync',         'Weekly operations update',              '2026-09-10', '10:00:00', '11:00:00', 'Completed', 7),
(8,  'Recruitment Drive',       'Shortlist candidates for interviews',   '2026-09-14', '15:00:00', '16:00:00', 'Completed', 8),
(9,  'Audit Preparation',       'Prepare documents for annual audit',    '2026-09-15', '11:00:00', '12:00:00', 'Completed', 9),
(10, 'Contract Review',         'Review vendor contracts',               '2026-09-16', '12:00:00', '13:00:00', 'Completed', 10),
(11, 'Client Pitch Rehearsal',  'Rehearse presentation for client',      '2026-09-21', '09:00:00', '10:30:00', 'Completed', 11),
(12, 'Brand Workshop',          'Workshop on brand identity',            '2026-09-22', '14:00:00', '16:00:00', 'Completed', 12),
(13, 'Server Migration',        'Plan migration to new servers',         '2026-10-01', '10:00:00', '11:30:00', 'Cancelled', 13),
(14, 'Process Improvement',     'Identify operational bottlenecks',      '2026-10-05', '09:00:00', '10:00:00', 'Scheduled', 14),
(15, 'Security Briefing',       'Annual IT security awareness briefing', '2026-10-06', '11:00:00', '12:00:00', 'Scheduled', 15),
(16, 'Legal Compliance',        'Discuss new compliance requirements',   '2026-10-08', '10:00:00', '11:00:00', 'Scheduled', 16),
(17, 'Financial Forecast',      'Prepare next year forecast',            '2026-10-12', '13:00:00', '14:30:00', 'Scheduled', 17),
(18, 'Social Media Planning',   'Plan content calendar for November',    '2026-10-14', '15:00:00', '16:00:00', 'Scheduled', 18),
(19, 'Sales Kickoff',           'Kickoff for Q4 sales campaign',         '2026-10-15', '09:30:00', '11:00:00', 'Scheduled', 19),
(20, 'Employee Engagement',     'Plan year-end engagement activities',   '2026-10-20', '14:00:00', '15:30:00', 'Scheduled', 20);


INSERT INTO Bookings (booking_id, meeting_id, room_id, booked_by, booking_date, booking_status) VALUES
(1,  1,  4,  1,  '2026-08-28', 'Confirmed'),
(2,  2,  7,  2,  '2026-08-29', 'Confirmed'),
(3,  3,  10, 3,  '2026-08-30', 'Confirmed'),
(4,  4,  13, 4,  '2026-09-03', 'Confirmed'),
(5,  5,  16, 5,  '2026-09-04', 'Confirmed'),
(6,  6,  19, 6,  '2026-09-05', 'Confirmed'),
(7,  7,  2,  7,  '2026-09-06', 'Confirmed'),
(8,  8,  5,  8,  '2026-09-10', 'Confirmed'),
(9,  9,  8,  9,  '2026-09-11', 'Confirmed'),
(10, 10, 11, 10, '2026-09-12', 'Confirmed'),
(11, 11, 14, 11, '2026-09-17', 'Confirmed'),
(12, 12, 17, 12, '2026-09-18', 'Confirmed'),
(13, 13, 20, 13, '2026-09-25', 'Cancelled'),
(14, 14, 3,  14, '2026-09-26', 'Confirmed'),
(15, 15, 6,  15, '2026-09-27', 'Confirmed'),
(16, 16, 9,  16, '2026-09-28', 'Pending'),
(17, 17, 12, 17, '2026-09-28', 'Confirmed'),
(18, 18, 15, 18, '2026-09-29', 'Pending'),
(19, 19, 18, 19, '2026-09-29', 'Confirmed'),
(20, 20, 1,  20, '2026-09-29', 'Pending');


INSERT INTO Participants (meeting_id, user_id, attendance_status) VALUES
(1,  1,  'Present'),  (1,  2,  'Present'),
(2,  2,  'Present'),  (2,  3,  'Absent'),
(3,  3,  'Present'),  (3,  4,  'Present'),
(4,  4,  'Present'),  (4,  5,  'Present'),
(5,  5,  'Present'),  (5,  6,  'Absent'),
(6,  6,  'Present'),  (6,  7,  'Present'),
(7,  7,  'Present'),  (7,  8,  'Present'),
(8,  8,  'Present'),  (8,  9,  'Absent'),
(9,  9,  'Present'),  (9,  10, 'Present'),
(10, 10, 'Present'),  (10, 11, 'Present'),
(11, 11, 'Present'),  (11, 12, 'Present'),
(12, 12, 'Present'),  (12, 13, 'Absent'),
(13, 13, 'Invited'),  (13, 14, 'Declined'),
(14, 14, 'Accepted'), (14, 15, 'Invited'),
(15, 15, 'Accepted'), (15, 16, 'Accepted'),
(16, 16, 'Accepted'), (16, 17, 'Invited'),
(17, 17, 'Accepted'), (17, 18, 'Accepted'),
(18, 18, 'Accepted'), (18, 19, 'Invited'),
(19, 19, 'Accepted'), (19, 20, 'Accepted'),
(20, 20, 'Accepted'), (20, 1,  'Invited');


INSERT INTO Reports (report_id, report_type, generated_date, generated_by) VALUES
(1,  'Room Utilization',      '2026-09-05', 1),
(2,  'Monthly Bookings',      '2026-09-06', 15),
(3,  'Cancellation Summary',  '2026-09-07', 1),
(4,  'User Activity',         '2026-09-08', 2),
(5,  'Room Utilization',      '2026-09-10', 3),
(6,  'Monthly Bookings',      '2026-09-12', 7),
(7,  'Peak Hours Analysis',   '2026-09-14', 1),
(8,  'Department Usage',      '2026-09-15', 11),
(9,  'Cancellation Summary',  '2026-09-16', 15),
(10, 'User Activity',         '2026-09-18', 18),
(11, 'Room Utilization',      '2026-09-19', 2),
(12, 'Monthly Bookings',      '2026-09-20', 3),
(13, 'Peak Hours Analysis',   '2026-09-21', 7),
(14, 'Department Usage',      '2026-09-22', 1),
(15, 'Attendance Summary',    '2026-09-23', 11),
(16, 'Attendance Summary',    '2026-09-24', 18),
(17, 'Room Utilization',      '2026-09-25', 15),
(18, 'Cancellation Summary',  '2026-09-26', 2),
(19, 'Monthly Bookings',      '2026-09-28', 1),
(20, 'User Activity',         '2026-09-29', 15);
GO
























USE meeting_room_booking;
GO

-- 1. Add User
CREATE OR ALTER PROCEDURE sp_AddUser
@username VARCHAR(50), @password VARCHAR(255), @email VARCHAR(100),
@role VARCHAR(20), @first VARCHAR(50), @last VARCHAR(50)
AS
BEGIN
 IF EXISTS(SELECT 1 FROM Users WHERE username=@username OR email=@email)
  THROW 50001,'Username or email already exists.',1;
 INSERT INTO Users(username,password_hash,email,role,first_name,last_name)
 VALUES(@username,@password,@email,@role,@first,@last);
END;
GO

-- 2. Add Room
CREATE OR ALTER PROCEDURE sp_AddRoom
@name VARCHAR(50), @type VARCHAR(30), @capacity INT, @location VARCHAR(100)
AS
BEGIN
 IF @capacity<=0 THROW 50002,'Capacity must be positive.',1;
 INSERT INTO MeetingRooms(room_name,room_type,capacity,location)
 VALUES(@name,@type,@capacity,@location);
END;
GO

-- 3. Create Meeting
CREATE OR ALTER PROCEDURE sp_AddMeeting
@title VARCHAR(100), @purpose VARCHAR(255), @date DATE,
@start TIME, @end TIME, @organizer INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Users WHERE user_id=@organizer)
  THROW 50003,'Organizer not found.',1;
 IF @date<CAST(GETDATE() AS DATE)
  THROW 50004,'Meeting date cannot be in the past.',1;
 IF @end<=@start THROW 50005,'Invalid meeting time.',1;
 INSERT INTO Meetings(meeting_title,purpose,meeting_date,start_time,end_time,organized_by)
 VALUES(@title,@purpose,@date,@start,@end,@organizer);
END;
GO

-- 4. Book Room (checks overlapping bookings)
CREATE OR ALTER PROCEDURE sp_BookRoom
@meeting INT, @room INT, @user INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Meetings WHERE meeting_id=@meeting AND status='Scheduled')
  THROW 50006,'Scheduled meeting not found.',1;
 IF NOT EXISTS(SELECT 1 FROM MeetingRooms WHERE room_id=@room AND status='Available')
  THROW 50007,'Room unavailable.',1;
 IF NOT EXISTS(SELECT 1 FROM Users WHERE user_id=@user)
  THROW 50008,'Booking user not found.',1;
 IF EXISTS(SELECT 1 FROM Bookings WHERE meeting_id=@meeting)
  THROW 50009,'Meeting already booked.',1;
 IF EXISTS(
  SELECT 1 FROM Bookings b JOIN Meetings old ON old.meeting_id=b.meeting_id
  JOIN Meetings new ON new.meeting_id=@meeting
  WHERE b.room_id=@room AND b.booking_status<>'Cancelled'
  AND old.meeting_date=new.meeting_date
  AND old.start_time<new.end_time AND old.end_time>new.start_time
  AND old.status<>'Cancelled')
  THROW 50010,'Room already booked at this time.',1;
 INSERT INTO Bookings(meeting_id,room_id,booked_by,booking_date,booking_status)
 VALUES(@meeting,@room,@user,CAST(GETDATE() AS DATE),'Confirmed');
END;
GO

-- 5. Add Participant
CREATE OR ALTER PROCEDURE sp_AddParticipant
@meeting INT, @user INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Meetings WHERE meeting_id=@meeting)
  THROW 50011,'Meeting not found.',1;
 IF NOT EXISTS(SELECT 1 FROM Users WHERE user_id=@user)
  THROW 50012,'User not found.',1;
 IF EXISTS(SELECT 1 FROM Participants WHERE meeting_id=@meeting AND user_id=@user)
  THROW 50013,'Participant already exists.',1;
 INSERT INTO Participants(meeting_id,user_id) VALUES(@meeting,@user);
END;
GO

-- 6. Cancel Booking
CREATE OR ALTER PROCEDURE sp_CancelBooking @id INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Bookings WHERE booking_id=@id)
  THROW 50014,'Booking not found.',1;
 UPDATE Bookings SET booking_status='Cancelled' WHERE booking_id=@id;
END;
GO

-- 7. Update Meeting Status
CREATE OR ALTER PROCEDURE sp_UpdateMeetingStatus
@id INT, @status VARCHAR(20)
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Meetings WHERE meeting_id=@id)
  THROW 50015,'Meeting not found.',1;
 IF @status NOT IN ('Scheduled','Completed','Cancelled')
  THROW 50016,'Invalid status.',1;
 UPDATE Meetings SET status=@status WHERE meeting_id=@id;
END;
GO

-- 8. Update Participant Attendance
CREATE OR ALTER PROCEDURE sp_UpdateAttendance
@meeting INT, @user INT, @status VARCHAR(20)
AS
BEGIN
 IF @status NOT IN ('Invited','Accepted','Declined','Present','Absent')
  THROW 50017,'Invalid attendance status.',1;
 IF NOT EXISTS(SELECT 1 FROM Participants WHERE meeting_id=@meeting AND user_id=@user)
  THROW 50018,'Participant not found.',1;
 UPDATE Participants SET attendance_status=@status
 WHERE meeting_id=@meeting AND user_id=@user;
END;
GO

-- 9. Create Report Record
CREATE OR ALTER PROCEDURE sp_AddReport
@type VARCHAR(50), @user INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Users WHERE user_id=@user)
  THROW 50019,'Report user not found.',1;
 INSERT INTO Reports(report_type,generated_date,generated_by)
 VALUES(@type,CAST(GETDATE() AS DATE),@user);
END;
GO

-- 10. Get Meeting Details
CREATE OR ALTER PROCEDURE sp_GetMeetingDetails @id INT
AS
BEGIN
 IF NOT EXISTS(SELECT 1 FROM Meetings WHERE meeting_id=@id)
  THROW 50020,'Meeting not found.',1;
 SELECT m.*,b.room_id,b.booking_status
 FROM Meetings m LEFT JOIN Bookings b ON m.meeting_id=b.meeting_id
 WHERE m.meeting_id=@id;
END;
GO

-- TESTING: use IDs that exist in your database
EXEC sp_AddUser 'testuser','sample_hash','test@example.com',
-- 'Employee','Test','User';
-- EXEC sp_AddRoom 'Test Room','Conference',10,'First Floor';
-- EXEC sp_AddMeeting 'Team Meeting','Project discussion',
-- '2026-11-01','10:00','11:00',1;
-- EXEC sp_BookRoom 1,1,1;
-- EXEC sp_AddParticipant 1,1;
-- EXEC sp_UpdateAttendance 1,1,'Accepted';
-- EXEC sp_CancelBooking 1;
-- EXEC sp_UpdateMeetingStatus 1,'Completed';
-- EXEC sp_AddReport 'Booking Report',1;
-- EXEC sp_GetMeetingDetails 1;
GO



USE meeting_room_booking;
GO

-- Check existing data
SELECT * FROM Users;
SELECT * FROM MeetingRooms;
SELECT * FROM Meetings;
SELECT * FROM Bookings;
SELECT * FROM Participants;
SELECT * FROM Reports;
GO

-- 1. Test Add User
EXEC sp_AddUser 'testuser32','hash123','test32@example.com',
'Employee','Test','User';
GO

-- 2. Test Add Room
EXEC sp_AddRoom 'Test Room 32','Conference',10,'First Floor';
GO

-- 3. Test Add Meeting (uses existing user)
DECLARE @uid INT = (SELECT TOP 1 user_id FROM Users);
EXEC sp_AddMeeting 'Testing Meeting','Procedure testing',
'2026-11-01','10:00','11:00',@uid;
GO

-- Get IDs of test records
DECLARE @uid INT = (SELECT user_id FROM Users WHERE username='testuser32');
DECLARE @rid INT = (SELECT room_id FROM MeetingRooms WHERE room_name='Test Room 32');
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');

-- 4. Test Book Room
EXEC sp_BookRoom @mid,@rid,@uid;
GO

-- 5. Test Add Participant
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');
DECLARE @uid INT = (SELECT user_id FROM Users WHERE username='testuser32');
EXEC sp_AddParticipant @mid,@uid;
GO

-- 6. Test Update Attendance
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');
DECLARE @uid INT = (SELECT user_id FROM Users WHERE username='testuser32');
EXEC sp_UpdateAttendance @mid,@uid,'Accepted';
GO

-- 7. Test Update Meeting Status
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');
EXEC sp_UpdateMeetingStatus @mid,'Completed';
GO

-- 8. Test Add Report
DECLARE @uid INT = (SELECT user_id FROM Users WHERE username='testuser32');
EXEC sp_AddReport 'Testing Report',@uid;
GO

-- 9. Test Get Meeting Details
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');
EXEC sp_GetMeetingDetails @mid;
GO

-- 10. Test Cancel Booking
DECLARE @mid INT = (SELECT meeting_id FROM Meetings WHERE meeting_title='Testing Meeting');
DECLARE @bid INT = (SELECT booking_id FROM Bookings WHERE meeting_id=@mid);
EXEC sp_CancelBooking @bid;
GO

-- Verify results
SELECT * FROM Users WHERE username='testuser32';
SELECT * FROM MeetingRooms WHERE room_name='Test Room 32';
SELECT * FROM Meetings WHERE meeting_title='Testing Meeting';
SELECT * FROM Bookings;
SELECT * FROM Participants;
SELECT * FROM Reports;
GO























USE meeting_room_booking;
GO

-- SCALAR-VALUED FUNCTIONS (4)

-- 1. Meeting duration in minutes
CREATE OR ALTER FUNCTION fn_MeetingDuration(@id INT)
RETURNS INT
AS
BEGIN
 DECLARE @result INT;
 SELECT @result=DATEDIFF(MINUTE,start_time,end_time)
 FROM Meetings WHERE meeting_id=@id;
 RETURN @result;
END;
GO

-- 2. Count meeting participants
CREATE OR ALTER FUNCTION fn_ParticipantCount(@id INT)
RETURNS INT
AS
BEGIN
 DECLARE @n INT;
 SELECT @n=COUNT(*) FROM Participants WHERE meeting_id=@id;
 RETURN ISNULL(@n,0);
END;
GO

-- 3. Count user's non-cancelled bookings
CREATE OR ALTER FUNCTION fn_UserBookings(@id INT)
RETURNS INT
AS
BEGIN
 DECLARE @n INT;
 SELECT @n=COUNT(*) FROM Bookings
 WHERE booked_by=@id AND booking_status<>'Cancelled';
 RETURN ISNULL(@n,0);
END;
GO

-- 4. Get room status
CREATE OR ALTER FUNCTION fn_RoomStatus(@id INT)
RETURNS VARCHAR(20)
AS
BEGIN
 DECLARE @s VARCHAR(20);
 SELECT @s=status FROM MeetingRooms WHERE room_id=@id;
 RETURN ISNULL(@s,'Unknown');
END;
GO

-- INLINE TABLE-VALUED FUNCTIONS (3)

-- 5. Meetings organized by a user
CREATE OR ALTER FUNCTION fn_UserMeetings(@id INT)
RETURNS TABLE
AS RETURN
(SELECT * FROM Meetings WHERE organized_by=@id);
GO

-- 6. Available rooms
CREATE OR ALTER FUNCTION fn_AvailableRooms()
RETURNS TABLE
AS RETURN
(SELECT * FROM MeetingRooms WHERE status='Available');
GO

-- 7. Participants of a meeting
CREATE OR ALTER FUNCTION fn_MeetingParticipants(@id INT)
RETURNS TABLE
AS RETURN
(SELECT u.user_id,u.username,p.attendance_status
 FROM Participants p JOIN Users u ON p.user_id=u.user_id
 WHERE p.meeting_id=@id);
GO

-- MULTI-STATEMENT TABLE-VALUED FUNCTIONS (3)

-- 8. Booking details for a user
CREATE OR ALTER FUNCTION fn_BookingDetails(@id INT)
RETURNS @t TABLE
(booking_id INT,room_name VARCHAR(50),meeting_title VARCHAR(100),
 booking_status VARCHAR(20))
AS
BEGIN
 INSERT INTO @t
 SELECT b.booking_id,r.room_name,m.meeting_title,b.booking_status
 FROM Bookings b JOIN MeetingRooms r ON b.room_id=r.room_id
 JOIN Meetings m ON b.meeting_id=m.meeting_id
 WHERE b.booked_by=@id;
 RETURN;
END;
GO

-- 9. Meetings and participant counts for a date
CREATE OR ALTER FUNCTION fn_MeetingSummary(@date DATE)
RETURNS @t TABLE
(meeting_id INT,meeting_title VARCHAR(100),
 participant_count INT,duration_minutes INT)
AS
BEGIN
 INSERT INTO @t
 SELECT m.meeting_id,m.meeting_title,COUNT(p.user_id),
 DATEDIFF(MINUTE,m.start_time,m.end_time)
 FROM Meetings m LEFT JOIN Participants p ON m.meeting_id=p.meeting_id
 WHERE m.meeting_date=@date
 GROUP BY m.meeting_id,m.meeting_title,m.start_time,m.end_time;
 RETURN;
END;
GO

-- 10. Booking history for a room
CREATE OR ALTER FUNCTION fn_RoomHistory(@id INT)
RETURNS @t TABLE
(booking_id INT,meeting_id INT,booking_status VARCHAR(20),booking_date DATE)
AS
BEGIN
 INSERT INTO @t
 SELECT booking_id,meeting_id,booking_status,booking_date
 FROM Bookings WHERE room_id=@id;
 RETURN;
END;
GO

-- TESTING QUERIES: replace IDs/dates with existing data
SELECT dbo.fn_MeetingDuration(1) AS DurationMinutes;
SELECT dbo.fn_ParticipantCount(1) AS ParticipantCount;
SELECT dbo.fn_UserBookings(1) AS UserBookings;
SELECT dbo.fn_RoomStatus(1) AS RoomStatus;
SELECT * FROM dbo.fn_UserMeetings(1);
SELECT * FROM dbo.fn_AvailableRooms();
SELECT * FROM dbo.fn_MeetingParticipants(1);
SELECT * FROM dbo.fn_BookingDetails(1);
SELECT * FROM dbo.fn_MeetingSummary('2026-11-01');
SELECT * FROM dbo.fn_RoomHistory(1);
GO



-- Select existing IDs for testing
DECLARE @uid INT = (SELECT TOP 1 user_id FROM Users ORDER BY user_id);
DECLARE @rid INT = (SELECT TOP 1 room_id FROM MeetingRooms ORDER BY room_id);
DECLARE @mid INT = (SELECT TOP 1 meeting_id FROM Meetings ORDER BY meeting_id);

-- 1. Test Meeting Duration
SELECT dbo.fn_MeetingDuration(@mid) AS DurationMinutes;

-- 2. Test Participant Count
SELECT dbo.fn_ParticipantCount(@mid) AS TotalParticipants;

-- 3. Test User Bookings
SELECT dbo.fn_UserBookings(@uid) AS TotalBookings;

-- 4. Test Room Status
SELECT dbo.fn_RoomStatus(@rid) AS RoomStatus;

-- 5. Test User Meetings
SELECT * FROM dbo.fn_UserMeetings(@uid);

-- 6. Test Available Rooms
SELECT * FROM dbo.fn_AvailableRooms();

-- 7. Test Meeting Participants
SELECT * FROM dbo.fn_MeetingParticipants(@mid);

-- 8. Test Booking Details
SELECT * FROM dbo.fn_BookingDetails(@uid);

-- 9. Test Meeting Summary
SELECT * FROM dbo.fn_MeetingSummary(CAST(GETDATE() AS DATE));

-- 10. Test Room History
SELECT * FROM dbo.fn_RoomHistory(@rid);
GO

-- Test invalid/nonexistent IDs
SELECT dbo.fn_MeetingDuration(-1) AS InvalidMeetingDuration;
SELECT dbo.fn_RoomStatus(-1) AS InvalidRoomStatus;
SELECT * FROM dbo.fn_UserMeetings(-1);
SELECT * FROM dbo.fn_BookingDetails(-1);
GO