# Jarvis feature updates

Say: “Hey Jarvis, add a command that opens my favourite websites: [URLs].”

Jarvis generates a feature in actions/user_*.py, validates Python syntax and its tool schema, and shows a CONFIRM/CANCEL banner with a review file. Click Confirm to apply the code and restart.

The separate updater backs up affected files, checks that new actions load and Gemini connects, and restores the old files if startup fails or cannot be verified within 60 seconds. A connection outage can also trigger rollback. This startup check does not prove the new feature behaves correctly: test its command after updating.

Generated feature source is stored under updates/<update ID>/staged. Backups, review notes and startup logs are in that same folder. updates/latest-status.json reports the outcome.

This first version only adds or edits user-created action modules. It cannot edit core code, credentials, dependencies or the recovery mechanism. It uses the existing Gemini API key; only the request, example action source and existing user feature code are sent for generation.

This is not a sandbox for generated Python. Review proposed source before confirming, especially features accessing files or external accounts. Existing general coding tools remain separate from this managed workflow.
