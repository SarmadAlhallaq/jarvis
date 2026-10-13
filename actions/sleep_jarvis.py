def sleep_jarvis(parameters=None, **kwargs):
    return 'Handled by the active Jarvis session; do not suspend Windows.'

TOOL = {'name': 'sleep_jarvis', 'description': 'Put ONLY Jarvis into wake-word standby. Use for sleep, go to sleep, stand down, نام. Does not sleep the PC, turn off the screen, close Jarvis or shut down Windows. The owner can wake Jarvis again with Hey Jarvis.', 'parameters': {'type': 'OBJECT', 'properties': {}}, 'handler': sleep_jarvis}
