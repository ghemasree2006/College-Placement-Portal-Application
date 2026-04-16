# College Placement Portal Application

## Overview

The College Placement Portal Application is a web-based system designed to streamline and manage the campus placement process. It provides a centralized platform for students, companies, and administrators to interact efficiently.

The system automates key placement activities such as student registration, company onboarding, job posting, and application tracking, reducing manual effort and improving transparency.

---

## Features

### Student

* Register and create a profile
* View available placement drives
* Apply for jobs
* Track application status and history

### Company

* Register and create company profile
* Post placement drives
* View applicants for each drive
* Manage recruitment process

### Admin

* Manage student and company accounts
* Approve or reject company registrations
* Monitor placement drives
* Control and oversee the entire system

---

## Tech Stack

* Backend: Flask (Python)
* Frontend: HTML, CSS (Jinja Templates)
* Database: SQLite
* Other: Session management, form handling

---

## Project Structure

```
placement_portal/
│
├── app.py                  # Main Flask application
├── myportal.db             # SQLite database
├── requirements.txt        # Required Python libraries
├── templates/              # HTML templates
│   ├── admin_home.html
│   ├── student_home.html
│   ├── company_home.html
│   └── ... (other pages)
└── Project Report.pdf      # Documentation
```

---

## Installation and Setup

### 1. Clone the repository

```
git clone https://github.com/your-username/College-Placement-Portal-Application.git
cd College-Placement-Portal-Application
```

### 2. Install dependencies

```
pip install -r requirements.txt
```

### 3. Run the application

```
python app.py
```

### 4. Open in browser

```
http://127.0.0.1:5000/
```

---

## Database

The application uses SQLite as the database. Tables are automatically created when the application runs for the first time.

Main tables include:

* admin
* students
* companies
* drives
* applied

---

## Key Functionalities

* User authentication (login/logout using sessions)
* Role-based access (Admin, Student, Company)
* Placement drive management
* Application tracking system
* Approval workflows for companies and drives

---

## Future Enhancements

* Email notifications for application updates
* Resume upload feature
* Advanced filtering and search options
* Dashboard analytics for admin
* Deployment on cloud platform

---

## Conclusion

This project demonstrates a practical implementation of a placement management system using Flask and SQLite. It highlights concepts such as web development, database design, and user role management in a real-world scenario.

---
