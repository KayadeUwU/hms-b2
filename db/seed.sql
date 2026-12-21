-- Danh mục 6 loại phòng (Bảng 6.1) và dữ liệu mẫu R01–R04 (Bảng 2.3)
INSERT INTO RoomType (roomTypeId, roomTypeName, totalRooms) VALUES
    ('DK',  'Deluxe King',     40),
    ('DT',  'Deluxe Twin',     40),
    ('DTR', 'Deluxe Triple',   20),
    ('ES',  'Executive Suite', 20),
    ('ET',  'Executive Twin',  15),
    ('RR',  'Royal Room',       5);

INSERT INTO Reservation (reservationId, checkInDate, checkOutDate, status) VALUES
    ('R01', '2026-12-08', '2026-12-10', 'CONFIRMED'),
    ('R02', '2026-12-09', '2026-12-12', 'CONFIRMED'),
    ('R03', '2026-12-11', '2026-12-12', 'CONFIRMED'),
    ('R04', '2026-12-10', '2026-12-13', 'CANCELLED');

INSERT INTO ReservationDetail (reservationId, roomTypeId, quantity) VALUES
    ('R01', 'DK', 10),
    ('R02', 'DK', 35),
    ('R03', 'DK',  4),
    ('R04', 'DK', 10);
