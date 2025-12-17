ONLINE POLLING SYSTEM
=====================

PROJECT DESCRIPTION
-------------------
This is a simple web-based polling system that allows administrators to create polls and users to vote on them. The system includes user authentication - users can register and login to vote. Each user can only vote once per poll. Results are displayed instantly after voting.

FEATURES
--------
- User registration and login system
- Admin can create polls with multiple options
- Users can vote on available polls
- One vote per user per poll (user-based validation)
- Real-time result display with visual charts
- Clean and modern user interface
- Responsive design for mobile and desktop

TECHNOLOGIES USED
----------------
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: SQLite
- Icons: Font Awesome

INSTALLATION
------------
1. Make sure Python 3.7 or higher is installed on your system
2. Install required packages by running:
   pip install -r requirements.txt
3. Run the application:
   python app.py
4. Open your web browser and navigate to:
   http://localhost:5000

USAGE
-----
User Registration and Login:
- Click on "Register" in the navigation bar to create an account
- Enter username, email, and password (minimum 6 characters)
- After registration, click "Login" to access your account
- You can also vote without logging in (using IP-based tracking)

Admin Panel:
- Click on "Admin" in the navigation bar
- Enter a poll question
- Add at least 2 options (you can add more)
- Click "Create Poll" to create the poll

Voting:
- Go to the home page (Polls)
- Click on "Vote" button for any poll
- Select an option
- Click "Submit Vote"
- View results immediately

Viewing Results:
- Click on "Results" button from home page or poll page
- See vote counts and percentages
- Visual bar charts show the distribution

DATABASE
--------
The application uses SQLite database (polling.db) which is automatically created when you first run the application. The database contains four tables:
- users: Stores user accounts (username, email, password hash)
- polls: Stores poll questions
- options: Stores poll options
- votes: Stores user votes (linked to user accounts or IP addresses)

NOTE ON VOTING LIMITATION
-------------------------
The system tracks votes by user account for logged-in users, and by IP address for guests. Each user can only vote once per poll. Logged-in users have better vote tracking across different devices.

FILE STRUCTURE
--------------
app.py - Main Flask application
requirements.txt - Python dependencies
templates/ - HTML templates
  - base.html - Base template
  - index.html - Home page
  - admin.html - Admin panel
  - poll.html - Voting page
  - results.html - Results page
  - login.html - User login page
  - register.html - User registration page
static/ - Static files
  - style.css - Stylesheet
  - script.js - JavaScript file
polling.db - SQLite database (created automatically)

TROUBLESHOOTING
--------------
If you encounter any issues:
1. Make sure all dependencies are installed
2. Check if port 5000 is available
3. Ensure you have write permissions for the database file
4. Check the console for error messages

DEVELOPMENT
-----------
This is a simple polling system designed for learning purposes. The system includes:
- User authentication with password hashing
- Session management for logged-in users
- User-based vote tracking
- IP-based tracking for guest users

For production use, consider:
- Adding email verification
- Implementing password reset functionality
- Using a production-grade database
- Adding rate limiting and security measures
- Implementing admin role management

CONTACT
-------
For questions or issues, please refer to the project documentation.

