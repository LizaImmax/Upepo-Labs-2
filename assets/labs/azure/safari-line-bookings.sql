-- =====================================================================
-- Safari Line Sacco — bookings database (Upepo Labs, Azure Lab 4)
-- Fictional training data. Run in the Azure SQL Database query editor.
-- =====================================================================

-- Start clean (safe to re-run)
DROP TABLE IF EXISTS dbo.bookings;
DROP TABLE IF EXISTS dbo.vehicles;
DROP TABLE IF EXISTS dbo.routes;

CREATE TABLE dbo.routes (
    route_id      INT           NOT NULL PRIMARY KEY,
    origin        NVARCHAR(50)  NOT NULL,
    destination   NVARCHAR(50)  NOT NULL,
    fare_kes      INT           NOT NULL
);

CREATE TABLE dbo.vehicles (
    vehicle_id    INT           NOT NULL PRIMARY KEY,
    registration  VARCHAR(12)   NOT NULL UNIQUE,
    seats         INT           NOT NULL
);

CREATE TABLE dbo.bookings (
    booking_id    INT           NOT NULL PRIMARY KEY,
    route_id      INT           NOT NULL REFERENCES dbo.routes(route_id),
    vehicle_id    INT           NOT NULL REFERENCES dbo.vehicles(vehicle_id),
    travel_date   DATE          NOT NULL,
    departure     TIME(0)       NOT NULL,
    seat_no       INT           NOT NULL,
    passenger     NVARCHAR(80)  NOT NULL,
    phone         VARCHAR(15)   NOT NULL,
    fare_kes      INT           NOT NULL,
    paid_kes      INT           NOT NULL,
    status        VARCHAR(10)   NOT NULL CHECK (status IN ('CONFIRMED','CANCELLED')),
    created_at    DATETIME2(0)  NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT uq_seat UNIQUE (vehicle_id, travel_date, departure, seat_no)
);

INSERT INTO dbo.routes VALUES
(1,N'Nairobi',N'Nakuru',600),
(2,N'Nairobi',N'Eldoret',1200),
(3,N'Nakuru',N'Eldoret',700);

INSERT INTO dbo.vehicles VALUES
(1,'KDA 123A',14),
(2,'KDB 456B',14),
(3,'KDC 789C',33);

INSERT INTO dbo.bookings
  (booking_id, route_id, vehicle_id, travel_date, departure, seat_no, passenger, phone, fare_kes, paid_kes, status)
VALUES
(1001, 1, 1, '2026-12-19', '07:00', 6, N'Grace Wambui', '0759081935', 600, 600, 'CONFIRMED'),
(1002, 1, 1, '2026-12-19', '07:00', 3, N'Brian Kariuki', '0715032582', 600, 600, 'CONFIRMED'),
(1003, 1, 1, '2026-12-19', '07:00', 7, N'Njeri Barasa', '0719375836', 600, 600, 'CONFIRMED'),
(1004, 1, 1, '2026-12-19', '07:00', 11, N'Chebet Barasa', '0717933677', 600, 0, 'CANCELLED'),
(1005, 1, 1, '2026-12-19', '07:00', 1, N'Tabitha Wambui', '0739962626', 600, 600, 'CONFIRMED'),
(1006, 1, 1, '2026-12-19', '07:00', 2, N'Wanjiru Kiprop', '0787457446', 600, 600, 'CONFIRMED'),
(1007, 2, 3, '2026-12-19', '06:30', 7, N'Joy Barasa', '0729361589', 1200, 1200, 'CONFIRMED'),
(1008, 2, 3, '2026-12-19', '06:30', 1, N'Daniel Atieno', '0785196458', 1200, 0, 'CANCELLED'),
(1009, 2, 3, '2026-12-19', '06:30', 4, N'Yusuf Njoroge', '0723831903', 1200, 1200, 'CONFIRMED'),
(1010, 2, 3, '2026-12-19', '06:30', 13, N'Tabitha Kariuki', '0759982352', 1200, 1200, 'CONFIRMED'),
(1011, 2, 3, '2026-12-19', '06:30', 9, N'Samuel Mwangi', '0785748230', 1200, 1200, 'CONFIRMED'),
(1012, 2, 3, '2026-12-19', '06:30', 3, N'Victor Kariuki', '0776627625', 1200, 1200, 'CONFIRMED'),
(1013, 3, 1, '2026-12-19', '09:00', 9, N'Lilian Atieno', '0743343251', 700, 0, 'CANCELLED'),
(1014, 3, 1, '2026-12-19', '09:00', 7, N'Faith Mohamed', '0720986393', 700, 700, 'CONFIRMED'),
(1015, 3, 1, '2026-12-19', '09:00', 6, N'Joy Ali', '0756100526', 700, 700, 'CONFIRMED'),
(1016, 3, 1, '2026-12-19', '09:00', 8, N'Otieno Atieno', '0791733095', 700, 700, 'CONFIRMED'),
(1017, 3, 1, '2026-12-19', '09:00', 10, N'Daniel Barasa', '0732140838', 700, 0, 'CANCELLED'),
(1018, 3, 1, '2026-12-19', '09:00', 11, N'Kevin Ouma', '0775627516', 700, 700, 'CONFIRMED'),
(1019, 1, 1, '2026-12-20', '07:00', 1, N'Zawadi Wekesa', '0789774974', 600, 600, 'CONFIRMED'),
(1020, 1, 1, '2026-12-20', '07:00', 11, N'Tabitha Nyambura', '0719229206', 600, 0, 'CANCELLED'),
(1021, 1, 1, '2026-12-20', '07:00', 2, N'Chebet Cheruiyot', '0773632401', 600, 600, 'CONFIRMED'),
(1022, 1, 1, '2026-12-20', '07:00', 9, N'Yusuf Mwangi', '0718142912', 600, 600, 'CONFIRMED'),
(1023, 1, 1, '2026-12-20', '07:00', 10, N'Zawadi Atieno', '0796856164', 600, 600, 'CONFIRMED'),
(1024, 1, 1, '2026-12-20', '07:00', 6, N'Yusuf Nyambura', '0748197765', 600, 600, 'CONFIRMED'),
(1025, 1, 1, '2026-12-20', '07:00', 13, N'Moses Wekesa', '0713028344', 600, 600, 'CONFIRMED'),
(1026, 2, 3, '2026-12-20', '06:30', 6, N'Mercy Atieno', '0727359750', 1200, 1200, 'CONFIRMED'),
(1027, 2, 3, '2026-12-20', '06:30', 3, N'Halima Kilonzo', '0762472380', 1200, 0, 'CANCELLED'),
(1028, 2, 3, '2026-12-20', '06:30', 10, N'Purity Mwangi', '0732329304', 1200, 1200, 'CONFIRMED'),
(1029, 2, 3, '2026-12-20', '06:30', 2, N'Moses Cheruiyot', '0728377915', 1200, 0, 'CANCELLED'),
(1030, 2, 3, '2026-12-20', '06:30', 8, N'Njeri Cheruiyot', '0765740154', 1200, 1200, 'CONFIRMED'),
(1031, 2, 3, '2026-12-20', '06:30', 1, N'Yusuf Kilonzo', '0740970943', 1200, 1200, 'CONFIRMED'),
(1032, 2, 3, '2026-12-20', '06:30', 4, N'Chebet Njoroge', '0730306925', 1200, 1200, 'CONFIRMED'),
(1033, 3, 1, '2026-12-20', '09:00', 11, N'Joy Odhiambo', '0729552354', 700, 700, 'CONFIRMED'),
(1034, 3, 1, '2026-12-20', '09:00', 4, N'Samuel Wekesa', '0791847639', 700, 700, 'CONFIRMED'),
(1035, 3, 1, '2026-12-20', '09:00', 1, N'Kevin Ouma', '0779188088', 700, 700, 'CONFIRMED'),
(1036, 3, 1, '2026-12-20', '09:00', 8, N'Wanjiru Kiprop', '0771289682', 700, 0, 'CANCELLED'),
(1037, 3, 1, '2026-12-20', '09:00', 10, N'Mercy Kilonzo', '0763428001', 700, 700, 'CONFIRMED'),
(1038, 3, 1, '2026-12-20', '09:00', 3, N'Moses Wambui', '0774628898', 700, 700, 'CONFIRMED'),
(1039, 3, 1, '2026-12-20', '09:00', 5, N'Moses Kiprop', '0735583179', 700, 700, 'CONFIRMED');

-- Quick check: you should see 39 bookings
SELECT COUNT(*) AS total_bookings FROM dbo.bookings;
