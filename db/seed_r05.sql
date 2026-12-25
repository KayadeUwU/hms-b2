-- Dữ liệu giả định riêng cho ca nhận vượt (Bảng 5.2). Chạy SAU seed.sql.
-- Đêm 11/12 loại DK có 35 + 4 + 3 = 42 phòng bị chiếm trên tổng 40.
INSERT INTO Reservation (reservationId, guestName, source, checkInDate, arrivalTime, checkOutDate, status) VALUES
    ('R05', 'Vũ Đức Anh', 'Lễ tân', '2026-12-11', '18:00', '2026-12-12', 'CONFIRMED');

INSERT INTO ReservationDetail (reservationId, roomTypeId, quantity) VALUES
    ('R05', 'DK', 3);
