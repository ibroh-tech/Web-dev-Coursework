before running the project make sure to install all the requirements
* first create a virtual environment with command python -m venv venv
* activate the virtual environment with command venv\Scripts\activate
* then install all the requirements with command pip install -r requirements.txt
* then create a .env file in root directory and add your database credentials right layout is like this:

SECRET_KEY = your_secret_key
DB_HOST = your_db_host
DB_USER = db_user
DB_PASSWORD = your_db_password
DB_NAME = db_name


* then in the terminal run command python app.py 
* then go to localhost:5000
* enjoy!




to access admin panel first create an account,  ready scripts to create admin is written in root directory with filename admin.py
then go to localhost:5000/admin-login and there you can add books.