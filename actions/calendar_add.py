from datetime import datetime
from core.google_account import service, credentials
from core import confirm


def event_body(p):
    title = str(p.get('title', '')).strip()
    if not title:
        raise ValueError('An event title is required.')
    start = datetime.fromisoformat(str(p.get('start', '')).replace('Z', '+00:00'))
    end = datetime.fromisoformat(str(p.get('end', '')).replace('Z', '+00:00'))
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise ValueError('Start and end must have timezone offsets, with end after start.')
    return {'summary':title, 'start':{'dateTime':start.isoformat()},
            'end':{'dateTime':end.isoformat()},
            'location':str(p.get('location', '')),
            'description':str(p.get('description', ''))}


def calendar_add(parameters=None, **kwargs):
    try:
        body = event_body(parameters or {})
        credentials()  # Do not offer a confirmation when editing is not authorized.
        if confirm.pending_title():
            return 'Answer the existing confirmation on screen first.'
        detail = (f"Primary calendar: {body['summary']}\n"
                  f"Start: {body['start']['dateTime']}\nEnd: {body['end']['dateTime']}\n"
                  f"Location: {body['location']}\nDescription: {body['description']}")
        def insert():
            event = service('calendar','v3').events().insert(
                calendarId='primary', body=body, sendUpdates='none').execute()
            return 'Event created: ' + event.get('htmlLink', event.get('id', ''))
        return confirm.request('calendar_add', 'Add calendar event', detail, insert)
    except Exception as exc:
        return f'Event was not created: {exc}'


TOOL = {'name':'calendar_add',
    'description':'Propose an event on the primary Google Calendar, then create it only after the local user clicks the on-screen CONFIRM button. Ask for missing title, date, start time or duration first. Use Asia/Amman (+03:00) unless user specifies another timezone. No attendees or invitations. Do not claim success while confirmation is pending.',
    'parameters':{'type':'OBJECT','properties':{
        'title':{'type':'STRING'},
        'start':{'type':'STRING','description':'RFC3339 start with timezone offset'},
        'end':{'type':'STRING','description':'RFC3339 end with timezone offset'},
        'location':{'type':'STRING'},'description':{'type':'STRING'}},
        'required':['title','start','end']}, 'handler':calendar_add}
