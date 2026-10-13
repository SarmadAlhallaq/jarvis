from core.google_account import credentials

if __name__ == '__main__':
    try:
        credentials(interactive=True)
        print('Google connected. Jarvis can read Gmail and read/create Calendar events.')
    except Exception as exc:
        print(f'Connection incomplete: {exc}')
    input('Press Enter to close.')
