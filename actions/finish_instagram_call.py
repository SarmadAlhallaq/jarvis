def finish(parameters=None, **kwargs):
    # This tool is implemented inline in main, where the caller transcript gate lives.
    return 'The live call controller must verify caller goodbye before ending the call.'


TOOL = {'name': 'finish_instagram_call',
    'description': 'Finish the current Instagram conversation only after the caller explicitly says goodbye/bye. Say a brief goodbye first, then invoke this. Never hang up merely because the question was answered, from silence, or from a timer. Live controller verifies the caller transcript. User may stop via call mode off.',
    'parameters': {'type': 'OBJECT', 'properties': {}}, 'handler': finish}
