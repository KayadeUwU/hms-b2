-- Danh mục 6 loại phòng (Bảng 7.1)
INSERT INTO RoomType (roomTypeId, roomTypeName, totalRooms) VALUES
    ('DK',  'Deluxe King',     40),
    ('DT',  'Deluxe Twin',     40),
    ('DTR', 'Deluxe Triple',   20),
    ('ES',  'Executive Suite', 20),
    ('ET',  'Executive Twin',  15),
    ('RR',  'Royal Room',       5);

-- Lượt đặt đã chốt (CONFIRMED chiếm phòng, CANCELLED không chiếm phòng)
INSERT INTO Reservation (reservationId, guestName, source, checkInDate, arrivalTime, checkOutDate, status) VALUES
    ('R01', 'Nguyễn Văn Bình',        'Lễ tân',  '2026-12-08', '14:00', '2026-12-10', 'CONFIRMED'),
    ('R02', 'Đoàn Hội nghị Sao Mai',  'Email',   '2026-12-09', '13:00', '2026-12-12', 'CONFIRMED'),
    ('R03', 'Lê Thu Hà',              'Website', '2026-12-11', '15:00', '2026-12-12', 'CONFIRMED'),
    ('R04', 'Công ty Hải Âu',         'Đại lý',  '2026-12-10', '14:00', '2026-12-13', 'CANCELLED'),
    ('R06', 'Đoàn Giáo viên Hòa Bình','Đại lý',  '2026-12-09', '12:00', '2026-12-11', 'CONFIRMED'),
    ('R07', 'Công ty Thành Đạt',      'Email',   '2026-12-10', '14:00', '2026-12-13', 'CONFIRMED'),
    ('R08', 'Phạm Quốc Huy',          'Website', '2026-12-11', '16:00', '2026-12-12', 'CONFIRMED'),
    ('R09', 'Đoàn Doanh nhân Á Châu', 'Đại lý',  '2026-12-11', '11:00', '2026-12-13', 'CONFIRMED');

INSERT INTO ReservationDetail (reservationId, roomTypeId, quantity) VALUES
    ('R01', 'DK', 10),
    ('R02', 'DK', 35),
    ('R03', 'DK',  4),
    ('R04', 'DK', 10),
    ('R06', 'DT', 18),
    ('R07', 'DT', 10),
    ('R08', 'DT', 15),
    ('R09', 'ES',  8);

-- Yêu cầu đặt phòng từ bước B1, đang chờ bước B2 kiểm tra (PENDING không chiếm phòng)
INSERT INTO Reservation (reservationId, guestName, source, checkInDate, arrivalTime, checkOutDate, status) VALUES
    ('REQ-001', 'Đoàn Công ty Minh Anh',  'Email / Đại lý', '2026-12-10', '14:00', '2026-12-13', 'PENDING'),
    ('REQ-002', 'Trần Thị Lan',           'Website',        '2026-12-10', '15:00', '2026-12-13', 'PENDING'),
    ('REQ-003', 'Đoàn Du lịch Phương Nam','Điện thoại',     '2026-12-11', '13:00', '2026-12-13', 'PENDING'),
    ('REQ-004', 'Hoàng Minh Tuấn',        'Website',        '2026-12-12', '14:00', '2026-12-14', 'CANCELLED');

INSERT INTO ReservationDetail (reservationId, roomTypeId, quantity) VALUES
    ('REQ-001', 'DK', 3),
    ('REQ-001', 'DT', 2),
    ('REQ-002', 'DK', 1),
    ('REQ-003', 'DK', 2),
    ('REQ-003', 'ES', 1),
    ('REQ-004', 'RR', 1);
