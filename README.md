Installation:

git clone https://github.com/exsay07/telegram-account-manager.git
cd telegram-account-manager
pip install -r requirements.txt
python main.py

-------------------------

Getting API Credentials

Go to my.telegram.org and log in
Open API development tools
Create a new app — you'll get api_id and api_hash
Use these when adding an account in the tool

-------------------------
Features

Account management
Add and save multiple accounts with session persistence
2FA support
Remove accounts

Actions library

Get account info
Join groups/channels by username or invite link
Leave groups/channels
Send messages to users or groups
Change username, bio, name
Get user info
List group members
Get Telegram login code — reads the latest code sent by Telegram (useful when logging in from a new device)

Batch mode

Select multiple accounts and run any action on all of them at once
Configurable delay between accounts
