from model.Vaccine import Vaccine
from model.Caregiver import Caregiver
from model.Patient import Patient
from util.Util import Util
from db.ConnectionManager import ConnectionManager
import sqlite3
import datetime


'''
objects to keep track of the currently logged-in user
Note: it is always true that at most one of currentCaregiver and currentPatient is not null
        since only one user can be logged-in at a time
'''
current_patient = None
current_caregiver = None
next_reservation_id = None

# for extra credit:
def is_strong_password(password):
    # cheeck that has at least 8 characters
    if len(password) < 8:
        return False

    # check that has at least one lowercase letter
    if not any(c.islower() for c in password):
        return False

    # cheeck that has at least one uppercase letter
    if not any(c.isupper() for c in password):
        return False

    # cheeck that has at least one letter and at least one number
    if not any(c.isalpha() for c in password):
        return False
    if not any(c.isdigit() for c in password):
        return False

    # cheeck that has at least one special character from ! @ # ?
    if not any(c in "!@#?" for c in password):
        return False

    return True

def create_patient(tokens):
    # create_patient <username> <password>
    # check 1: the length for tokens need to be exactly 3 to include all information (with the operation name)
    if len(tokens) != 3:
        print("Create patient failed")
        return

    username = tokens[1]
    password = tokens[2]

    # check password strength
    if not is_strong_password(password):
        print('Create patient failed, please use a strong password (8+ char, at least one upper and one lower, at least one letter and one number, and at least one special character, from "!", "@", "#", "?")')
        return
    
    # check 2: check if the username has been taken already
    if username_exists_patient(username):
        print("Username taken, try again")
        return

    salt = Util.generate_salt()
    hash = Util.generate_hash(password, salt)

    # create the caregiver
    patient = Patient(username, salt=salt, hash=hash)

    # save to caregiver information to our database
    try:
        patient.save_to_db()
    except sqlite3.Error as e:
        print("Create patient failed")
        return
    except Exception as e:
        print("Create patient failed")
        return
    print("Created user", username)


def create_caregiver(tokens):
    # create_caregiver <username> <password>
    # check 1: the length for tokens need to be exactly 3 to include all information (with the operation name)
    if len(tokens) != 3:
        print("Failed to create user.")
        return

    username = tokens[1]
    password = tokens[2]

    # check password strength
    if not is_strong_password(password):
        print('Create caregiver failed, please use a strong password (8+ char, at least one upper and one lower, at least one letter and one number, and at least one special character, from "!", "@", "#", "?")')
        return
    
    # check 2: check if the username has been taken already
    if username_exists_caregiver(username):
        print("Username taken, try again!")
        return

    salt = Util.generate_salt()
    hash = Util.generate_hash(password, salt)

    # create the caregiver
    caregiver = Caregiver(username, salt=salt, hash=hash)

    # save to caregiver information to our database
    try:
        caregiver.save_to_db()
    except sqlite3.Error as e:
        print("Failed to create user.")
        return
    except Exception as e:
        print("Failed to create user.")
        return
    print("Created user", username)


def username_exists_caregiver(username):
    cm = ConnectionManager()
    conn = cm.create_connection()

    select_username = "SELECT * FROM Caregivers WHERE Username = ?"
    try:
        cursor = conn.cursor()
        cursor.execute(select_username, (username,))
        #  returns false if the cursor is not before the first record or if there are no rows in the ResultSet.
        for row in cursor:
            cm.close_connection()
            return row['Username'] is not None
    except sqlite3.Error as e:
        print("Error occurred when checking username")
        cm.close_connection()
        return True
    except Exception as e:
        print("Error occurred when checking username")
        cm.close_connection()
        return True
    cm.close_connection()
    return False

def username_exists_patient(username):
    cm = ConnectionManager()
    conn = cm.create_connection()

    select_username = "SELECT * FROM Patients WHERE Username = ?"
    try:
        cursor = conn.cursor()
        cursor.execute(select_username, (username,))
        #  returns false if the cursor is not before the first record or if there are no rows in the ResultSet.
        for row in cursor:
            cm.close_connection()
            return row['Username'] is not None
    except sqlite3.Error as e:
        print("Error occurred when checking username")
        cm.close_connection()
        return True
    except Exception as e:
        print("Error occurred when checking username")
        cm.close_connection()
        return True
    cm.close_connection()
    return False

def login_patient(tokens):
    # login_patient <username> <password>
    # check 1: if someone's already logged-in, they need to log out first
    global current_patient
    if current_patient is not None or current_caregiver is not None:
        print("User already logged in, try again")
        return

    # check 2: the length for tokens need to be exactly 3 to include all information (with the operation name)
    if len(tokens) != 3:
        print("Login patient failed")
        return

    username = tokens[1]
    password = tokens[2]

    patient = None
    try:
        patient = Patient(username, password=password).get()
    except sqlite3.Error as e:
        print("Login patient failed")
        return
    except Exception as e:
        print("Login patient failed")
        return

    # check if the login was successful
    if patient is None:
        print("Login patient failed")
    else:
        print("Logged in as " + username)
        current_patient = patient


def login_caregiver(tokens):
    # login_caregiver <username> <password>
    # check 1: if someone's already logged-in, they need to log out first
    global current_caregiver
    if current_caregiver is not None or current_patient is not None:
        print("User already logged in.")
        return

    # check 2: the length for tokens need to be exactly 3 to include all information (with the operation name)
    if len(tokens) != 3:
        print("Login failed.")
        return

    username = tokens[1]
    password = tokens[2]

    caregiver = None
    try:
        caregiver = Caregiver(username, password=password).get()
    except sqlite3.Error as e:
        print("Login failed.")
        return
    except Exception as e:
        print("Login failed.")
        return

    # check if the login was successful
    if caregiver is None:
        print("Login failed.")
    else:
        print("Logged in as: " + username)
        current_caregiver = caregiver


def search_caregiver_schedule(tokens):
    global current_patient, current_caregiver

    # Check the login:
    if current_patient is None and current_caregiver is None:
        print("Please login first")
        return
    
    # Check the number of arguments:
    if len(tokens) != 2:
        print("Please try again")
        return
    
    date_str =  tokens[1]

    # Validate the date:
    try:
        y, m, d = map(int, date_str.split("-"))
        date_obj = datetime.datetime(y, m, d)
    except Exception:
        print("Please try again")
        return

    cm = ConnectionManager()
    conn = None

    try:
        conn = cm.create_connection()
        cursor = conn.cursor()

        # Write the caregiver query: 
        caregivers_query = """
            SELECT Username
            FROM Availabilities
            WHERE Time = ?
            ORDER BY Username ASC
        """
        cursor.execute(caregivers_query, (date_obj,))
        caregivers = [row["Username"] for row in cursor]

        # Write the vaccine query: 
        vaccines_query = """
            SELECT Name, Doses
            FROM Vaccines
            WHERE Doses > 0
            ORDER BY Name ASC
        """
        cursor = conn.cursor()
        cursor.execute(vaccines_query)
        vaccines = [(row["Name"], row["Doses"]) for row in cursor]

        # Print caregivers:
        print("Caregivers:")
        if len(caregivers) == 0:
            print("No caregivers available")
        else:
            for c in caregivers:
                print(c)

        # Print vaccines:
        print("Vaccines:")
        if len(vaccines) == 0:
            print("No vaccines available")
        else:
            for vname, doses in vaccines:
                print(vname, doses)

    except:
        print("Please try again")
    finally: 
        cm.close_connection()

def reserve(tokens):
    global current_patient, current_caregiver, next_reservation_id

    # check that someone is logged in
    if current_patient is None and current_caregiver is None:
        print("Please login first")
        return

    # check that the current user is a patient
    if current_patient is None and current_caregiver is not None:
        print("Please login as a patient")
        return

    # check argument length: reserve <date> <vaccine>
    if len(tokens) != 3:
        print("Please try again")
        return

    date_str = tokens[1]
    vaccine_name = tokens[2]

    # parse date string into a datetime object for availability lookup
    try:
        y, m, d = map(int, date_str.split("-"))
        date_obj = datetime.datetime(y, m, d)
    except Exception:
        print("Please try again")
        return

    cm = ConnectionManager()
    conn = None

    try:
        conn = cm.create_connection()
        cursor = conn.cursor()

        # check vaccine doses
        get_vaccine = """
            SELECT Doses
            FROM Vaccines
            WHERE Name = ?
        """
        cursor.execute(get_vaccine, (vaccine_name,))
        row = cursor.fetchone()

        if row is None or row["Doses"] is None or row["Doses"] <= 0:
            print("Not enough available doses")
            return

        # find available caregivers on the given date, ordered alphabetically
        get_caregiver = """
            SELECT Username
            FROM Availabilities
            WHERE Time = ?
            ORDER BY Username ASC
        """
        cursor.execute(get_caregiver, (date_obj,))
        caregiver_row = cursor.fetchone()

        if caregiver_row is None:
            print("No caregiver is available")
            return
        
        caregiver_username = caregiver_row["Username"]
        patient_username = current_patient.get_username()

        if next_reservation_id is None:
            get_reservation_id = """
                SELECT MAX(reservation_id) AS max_id
                FROM Reservations
            """
            cursor.execute(get_reservation_id)
            id_row = cursor.fetchone()
            if id_row is None or id_row["max_id"] is None:
                next_reservation_id = 1
            else:
                next_reservation_id = id_row["max_id"] + 1

        reservation_id = next_reservation_id

        # insert the reservation, explicitly storing reservation_id
        insert_reservation = """
            INSERT INTO Reservations (
                reservation_id,
                Patient_username,
                Caregiver_username,
                Vaccine_name,
                Date
            )
            VALUES (?, ?, ?, ?, ?)
        """
        cursor.execute(
            insert_reservation,
            (reservation_id, patient_username, caregiver_username, vaccine_name, date_str),
        )

        # decrement vaccine doses by one
        update_vaccine = """
            UPDATE Vaccines
            SET Doses = Doses - 1
            WHERE Name = ?
        """
        cursor.execute(update_vaccine, (vaccine_name,))

        # remove caregiver availability for that date
        delete_availability = """
            DELETE FROM Availabilities
            WHERE Time = ? AND Username = ?
        """
        cursor.execute(delete_availability, (date_obj, caregiver_username))

        # commit all changes
        conn.commit()

        # print success message in the required format
        print(f"Appointment ID {reservation_id}, Caregiver username {caregiver_username}")

    except sqlite3.Error:
        if conn is not None:
            conn.rollback()
        print("Please try again")
    except Exception:
        if conn is not None:
            conn.rollback()
        print("Please try again")
    finally:
        cm.close_connection()

def upload_availability(tokens):
    #  upload_availability <date>
    #  check 1: check if the current logged-in user is a caregiver
    global current_caregiver
    if current_caregiver is None:
        print("Please login as a caregiver first!")
        return

    # check 2: the length for tokens need to be exactly 2 to include all information (with the operation name)
    if len(tokens) != 2:
        print("Please try again!")
        return

    date = tokens[1]
    # assume input is hyphenated in the format yyyy-mm-dd
    date_tokens = date.split("-")
    year = int(date_tokens[0])
    month = int(date_tokens[1])
    day = int(date_tokens[2])
    try:
        d = datetime.datetime(year, month, day)
        current_caregiver.upload_availability(d)
    except sqlite3.Error as e:
        print("Upload Availability Failed")
        return
    except ValueError:
        print("Please enter a valid date!")
        return
    except Exception as e:
        print("Error occurred when uploading availability")
        return
    print("Availability uploaded!")


def cancel(tokens):
    global current_patient, current_caregiver

    # check login
    if current_patient is None and current_caregiver is None:
        print("Please login first")
        return

    # check argument length
    if len(tokens) != 2:
        print("Please try again")
        return

    # parse appointment id
    try:
        appointment_id = int(tokens[1])
    except ValueError:
        print("Please try again")
        return

    cm = ConnectionManager()
    conn = None

    try:
        conn = cm.create_connection()
        cursor = conn.cursor()

        # find the reservation
        select_reservation = """
            SELECT reservation_id, Patient_username, Caregiver_username, Vaccine_name, Date
            FROM Reservations
            WHERE reservation_id = ?
        """
        cursor.execute(select_reservation, (appointment_id,))
        row = cursor.fetchone()

        if row is None:
            print(f"Appointment ID {appointment_id} does not exist")
            return

        caregiver_username = row["Caregiver_username"]
        vaccine_name = row["Vaccine_name"]
        date_value = row["Date"]

        # convert date_value string back to datetime to match upload_availability
        y, m, d = map(int, date_value.split("-"))
        date_obj = datetime.datetime(y, m, d)
        
        # add caregiver availability back for that date
        insert_availability = """
            INSERT INTO Availabilities (Time, Username)
            VALUES (?, ?)
        """
        cursor.execute(insert_availability, (date_obj, caregiver_username))

        # increase vaccine doses by 1
        update_vaccine = """
            UPDATE Vaccines
            SET Doses = Doses + 1
            WHERE Name = ?
        """
        cursor.execute(update_vaccine, (vaccine_name,))

        # delete the reservation
        delete_reservation = """
            DELETE FROM Reservations
            WHERE reservation_id = ?
        """
        cursor.execute(delete_reservation, (appointment_id,))

        conn.commit()
        print(f"Appointment ID {appointment_id} has been successfully canceled")

    except sqlite3.Error:
        if conn is not None:
            conn.rollback()
        print("Please try again")
    except Exception:
        if conn is not None:
            conn.rollback()
        print("Please try again")
    finally:
        cm.close_connection()


def add_doses(tokens):
    #  add_doses <vaccine> <number>
    #  check 1: check if the current logged-in user is a caregiver
    global current_caregiver
    if current_caregiver is None:
        print("Please login as a caregiver first!")
        return

    #  check 2: the length for tokens need to be exactly 3 to include all information (with the operation name)
    if len(tokens) != 3:
        print("Please try again!")
        return

    vaccine_name = tokens[1]
    doses = int(tokens[2])
    vaccine = None
    try:
        vaccine = Vaccine(vaccine_name, doses).get()
    except sqlite3.Error as e:
        print("Error occurred when adding doses")
        return
    except Exception as e:
        print("Error occurred when adding doses")
        return

    # if the vaccine is not found in the database, add a new (vaccine, doses) entry.
    # else, update the existing entry by adding the new doses
    if vaccine is None:
        vaccine = Vaccine(vaccine_name, doses)
        try:
            vaccine.save_to_db()
        except sqlite3.Error as e:
            print("Error occurred when adding doses")
            return
        except Exception as e:
            print("Error occurred when adding doses")
            return
    else:
        # if the vaccine is not null, meaning that the vaccine already exists in our table
        try:
            vaccine.increase_available_doses(doses)
        except sqlite3.Error as e:
            print("Error occurred when adding doses")
            return
        except Exception as e:
            print("Error occurred when adding doses")
            return
    print("Doses updated!")


def show_appointments(tokens):
    global current_patient, current_caregiver

    # must be logged in
    if current_patient is None and current_caregiver is None:
        print("Please login first")
        return

    # no extra arguments allowed
    if len(tokens) != 1:
        print("Please try again")
        return

    cm = ConnectionManager()
    conn = None

    try:
        conn = cm.create_connection()
        cursor = conn.cursor()

        # caregiver view
        if current_caregiver is not None:
            username = current_caregiver.get_username()

            q = """
                SELECT reservation_id, Vaccine_name, Date, Patient_username
                FROM Reservations
                WHERE Caregiver_username = ?
                ORDER BY reservation_id asc
            """
            cursor.execute(q, (username,))
            rows = cursor.fetchall()
            
            if not rows:
                print("No appointments scheduled")
                return

            for row in rows:
                # ensure date prints without time
                date_str = str(row["Date"])
                print(row["reservation_id"], row["Vaccine_name"], date_str, row["Patient_username"])
            return

        # patient view
        if current_patient is not None:
            username = current_patient.get_username()

            q = """
                SELECT reservation_id, Vaccine_name, Date, Caregiver_username
                FROM Reservations
                WHERE Patient_username = ?
                ORDER BY reservation_id asc
            """
            cursor.execute(q, (username,))
            rows = cursor.fetchall()

            if not rows:
                print("No appointments scheduled")
                return

            for row in rows:
                date_str = str(row["Date"])
                print(row["reservation_id"], row["Vaccine_name"], date_str, row["Caregiver_username"])

    except:
        print("Please try again")
    finally:
        cm.close_connection()


def logout(tokens):
    global current_patient, current_caregiver

    if len(tokens) != 1:
        print("Please try again")
        return
    
    try:
        # if no one is logged in
        if current_patient is None and current_caregiver is None:
            print("Please login first")
            return

        # logged patient or caregiver out
        current_patient = None
        current_caregiver = None

        print("Successfully logged out")

    except Exception:
        print("Please try again")


def start():
    stop = False
    print("*** Please enter one of the following commands ***")
    print("> create_patient <username> <password>")  # //TODO: implement create_patient (Part 1)
    print("> create_caregiver <username> <password>")
    print("> login_patient <username> <password>")  # // TODO: implement login_patient (Part 1)
    print("> login_caregiver <username> <password>")
    print("> search_caregiver_schedule <date>")  # // TODO: implement search_caregiver_schedule (Part 2)
    print("> reserve <date> <vaccine>")  # // TODO: implement reserve (Part 2)
    print("> upload_availability <date>")
    print("> cancel <appointment_id>")  # // TODO: implement cancel (extra credit)
    print("> add_doses <vaccine> <number>")
    print("> show_appointments")  # // TODO: implement show_appointments (Part 2)
    print("> logout")  # // TODO: implement logout (Part 2)
    print("> quit")
    print()
    while not stop:
        response = ""
        print("> ", end='')

        try:
            response = str(input())
        except ValueError:
            print("Please try again!")
            break

        tokens = response.split(" ")
        if len(tokens) == 0:
            ValueError("Please try again!")
            continue
        operation = tokens[0]
        if operation == "create_patient":
            create_patient(tokens)
        elif operation == "create_caregiver":
            create_caregiver(tokens)
        elif operation == "login_patient":
            login_patient(tokens)
        elif operation == "login_caregiver":
            login_caregiver(tokens)
        elif operation == "search_caregiver_schedule":
            search_caregiver_schedule(tokens)
        elif operation == "reserve":
            reserve(tokens)
        elif operation == "upload_availability":
            upload_availability(tokens)
        elif operation == "cancel":
            cancel(tokens)
        elif operation == "add_doses":
            add_doses(tokens)
        elif operation == "show_appointments":
            show_appointments(tokens)
        elif operation == "logout":
            logout(tokens)
        elif operation == "quit":
            print("Bye!")
            stop = True
        else:
            print("Invalid operation name!")


if __name__ == "__main__":
    # start command line
    print()
    print("Welcome to the COVID-19 Vaccine Reservation Scheduling Application!")

    start()