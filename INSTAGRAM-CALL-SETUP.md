# Jarvis in an Instagram call through Chrome

Status: audio bridge not installed or tested. Jarvis is currently configured to speak through the USB audio device.

## First stage: let the caller hear Jarvis

1. Download VB-CABLE from https://vb-audio.com/Cable/.
2. Extract the ZIP. Run its setup as administrator and restart Windows as directed by the vendor.
3. Set Jarvis output to CABLE Input (VB-Audio Virtual Cable).
4. In Chrome microphone settings, choose CABLE Output (VB-Audio Virtual Cable), and allow Instagram to use it.
5. Start a test call manually with someone expecting a test. Give Jarvis a text instruction to introduce itself as your AI assistant and say a short message.

This first stage sends Jarvis speech to the call. Jarvis will still hear the local microphone, not the remote caller.

## Second stage: two-way conversation

Use two independent audio paths:

Chrome caller audio -> virtual cable A playback -> virtual cable A recording -> Jarvis input
Jarvis speech -> virtual cable B playback -> virtual cable B recording -> Chrome microphone

Configure a dedicated call mode before using this arrangement: disable the wake-word requirement, disable unsolicited greetings, and limit the assistant to conversation so a caller cannot issue computer-control commands. Decide what Jarvis should discuss before connecting the call.

Do not send both directions through the same cable: that can feed Jarvis its own speech.

USB monitoring of the call can be added after the audio paths work. No Instagram call has been placed as part of this setup.
