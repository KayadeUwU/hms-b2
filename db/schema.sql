-- Lược đồ 3 bảng (Mục 6.3). Yêu cầu từ bước B1 là Reservation có status = 'PENDING'.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS ReservationDetail;
DROP TABLE IF EXISTS Reservation;
DROP TABLE IF EXISTS RoomType;

CREATE TABLE RoomType (
    roomTypeId   VARCHAR(10) PRIMARY KEY NOT NULL,
    roomTypeName VARCHAR(60) NOT NULL,
    totalRooms   INTEGER     NOT NULL CHECK (totalRooms > 0)
);

CREATE TABLE Reservation (
    reservationId VARCHAR(20)  PRIMARY KEY NOT NULL,
    guestName     VARCHAR(120) NOT NULL,
    source        VARCHAR(40)  NOT NULL,
    checkInDate   DATE         NOT NULL,
    arrivalTime   TIME         NOT NULL,
    checkOutDate  DATE         NOT NULL CHECK (checkOutDate > checkInDate),
    status        VARCHAR(12)  NOT NULL CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED'))
);

CREATE TABLE ReservationDetail (
    reservationId VARCHAR(20) NOT NULL REFERENCES Reservation (reservationId),
    roomTypeId    VARCHAR(10) NOT NULL REFERENCES RoomType (roomTypeId),
    quantity      INTEGER     NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (reservationId, roomTypeId)
);
