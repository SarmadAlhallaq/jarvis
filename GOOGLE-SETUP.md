# Connect Jarvis to Google

The Gmail and Calendar reading tools are installed. Account authorization is not complete.

1. Open https://console.cloud.google.com/ and select or create a project for Jarvis.
2. Enable Gmail API and Google Calendar API in APIs & Services > Library.
3. Configure Google Auth Platform: app name Jarvis, your support/contact email, External audience for a personal account. In Testing mode, add your own Google email as a test user.
4. Under Clients, create an OAuth client with application type Desktop app. Download its JSON file.
5. Save the downloaded file as config/google-client.json inside this Jarvis-PC folder.
6. Run Connect Google.cmd. Your browser opens Google's authorization screen. Sign in yourself and approve the reading permissions you want to grant.
7. Ask Jarvis: Read my unread emails, or What's on my calendar tomorrow?

Requested scopes: gmail.readonly and calendar.events.readonly. These tools cannot send mail, delete mail, mark mail read, or create/change events. They read the primary calendar.

When you ask Jarvis to read or summarize, returned email/calendar content is sent to the Gemini service powering Jarvis. OAuth credentials and refresh tokens stay in local config files; do not share them. A Gemini API key cannot replace the Google OAuth client. Google may require renewed authorization for an app left in Testing mode.

Official guides:
https://developers.google.com/workspace/gmail/api/quickstart/python
https://developers.google.com/workspace/calendar/api/quickstart/python
