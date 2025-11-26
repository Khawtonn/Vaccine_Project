CREATE TABLE Patients (
    Username varchar(255),
    Salt BINARY(16),
    Hash BINARY(16),
    PRIMARY KEY (Username)
);

CREATE TABLE Caregivers (
    Username varchar(255),
    Salt BINARY(16),
    Hash BINARY(16),
    PRIMARY KEY (Username)
);

CREATE TABLE Vaccines (
    Name varchar(255),
    Doses int,
    PRIMARY KEY (Name)
);

CREATE TABLE Availabilities (
    Time date,
    Username varchar(255) REFERENCES Caregivers,
    PRIMARY KEY (Time, Username)
);

CREATE TABLE Reservations (
    reservation_id INTEGER, 
    Patient_username varchar(255) REFERENCES Patients,
    Caregiver_username varchar(255) REFERENCES Caregivers,
    Vaccine_name varchar(255) REFERENCES Vaccines,
    Date date,
    PRIMARY KEY (reservation_id, 
                 Patient_username, 
                 Caregiver_username, 
                 Vaccine_name)
);