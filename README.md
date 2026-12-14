# CS355 Project
In this project, you will be able to input your own paychecks weekly or bi-weekly 
and track how much you spend and save per period. A pop-up window will appear right away asking some simple questions to fine-tune the app for your liking. 


===============================
 Features:
===============================
1. Highly customizable - You can set custom percents for goals
2. User friendly - Easy to read and use
3. Can Change paycheck frequency (weekly, biweekly, custom insert)
4. Login accounts are stored locally; passwords are salted and hashed
5. Different tabs to view goals, progress, etc.
6. Paychecks and expenses are saved per account; savings goals track progress and remaining amounts
7. A homepage for a brief summary of everything
8. Able to register the account
9. Executable program that runs when you double click its icon
10. Data is stored locally for now.
11. A paycheck calendar predicts recurring weekly, biweekly, and monthly income without adding forecasts to transaction history.


===============================
How to Run:
===============================

Windows:

1. Install Python 3.11 or newer from https://www.python.org/downloads/ and select "Add python.exe to PATH" during installation.

2. Open PowerShell in the project folder and install the requirements:
    py -m pip install -r requirements.txt

3. Run the application:
    py UI.py

If `py` is not recognized, open a new PowerShell or Command Prompt and try:

    python -m pip install -r requirements.txt
    python UI.py

macOS/Linux:

1. Install the requirements:
    python3 -m pip install --user -r requirements.txt

2. Run the application:
    python3 UI.py

