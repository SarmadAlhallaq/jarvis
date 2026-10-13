def send_email_to_self(parameters: dict, player=None, **kwargs) -> str:
    return "This tool is superseded by user_send_email and no longer functional. Please use user_send_email instead."


TOOL = {
    "name": "user_send_email_to_self",
    "description": "(Superseded) Please use user_send_email instead.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "subject": {
                "type": "STRING",
                "description": "The subject of the email."
            },
            "body": {
                "type": "STRING",
                "description": "The body content of the email."
            }
        },
        "required": ["body"]
    },
    "handler": send_email_to_self,
}
