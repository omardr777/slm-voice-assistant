# Hadi's original storyboard (kept for reference)

This is the first draft. **The current script is in [HANDOFF.md](../HANDOFF.md#3-the-film).** Its style, the identity check, "all my cards" and the three cards were replaced.

Mohammed's Trip  
Motion graphics storyboard for the banking voice assistant demo  
## Format  
Length: About 60 seconds  
Canvas: 1920 × 1080, 30 fps, MP4  
Style: Flat 2D vector illustration with simple shapes, soft shadows and smooth easing. No live action.  
Audio: Three voice tracks: Narrator, Mohammed and the Voice Assistant. Add light background music and sound effects.  
Captions: Show English subtitles for every spoken line, at the bottom of the frame.  
## Style guide  
Colors: Use a deep navy background for the bank screens, warm daylight tones for the street, and one brand accent color for the assistant. Use red for "stolen" and "blocked" and green for "verified".  
Mohammed: A simple flat character with a casual travel outfit and a small crossbody bag. He needs four expressions: relaxed, shocked, focused and relieved.  
Thief: A dark silhouette with a motion blur that is never shown clearly.  
Voice Assistant: A glowing circle or orb that pulses when it speaks, with an animated sound waveform.  
Typography: A clean sans-serif typeface, such as Inter or Montserrat.  
## Shot list  
### Shot 1  0:00–0:04  The city street  
Visual: A slow pan across a flat illustrated skyline and a busy shopping street, with people moving in the background.  
Audio: City ambience and light, upbeat music.  
  
### Shot 2  0:04–0:11  Meet Mohammed  
Visual: Mohammed walks into frame, relaxed. His bag gets an "x-ray" reveal, and icons pop out one by one: a wallet, a phone and a passport.  
Narrator (V.O.): This is Mohammed. He's traveling light, with one small bag holding his wallet, his phone, and his passport.  
  
### Shot 3  0:11–0:14  The theft  
Visual: Mohammed stops at a shop window. The thief silhouette streaks past and the bag vanishes in a puff. The three icons fly out of frame. The colors shift toward red.  
SFX: A fast swoosh, then the music cuts and the ambience drops.  
  
### Shot 4  0:14–0:19  Shock  
Visual: Close-up of Mohammed's shocked face, with a slight camera shake.  
Narrator (V.O.): In a split second, everything he needed was gone.  
  
### Shot 5  0:19–0:23  To the laptop  
Visual: A quick transition: Mohammed at a café table opening his laptop. Zoom into the screen, which shows a bank website with a pulsing microphone button. He taps it and the assistant orb lights up.  
SFX: A soft activation chime.  
  
### Shot 6  0:23–0:26  The request  
Visual: Mohammed's speech appears as a live transcript bubble. The waveform reacts to his voice.  
Mohammed: Cancel all my bank cards. Right now!  
  
### Shot 7  0:26–0:35  Verification  
Visual: The orb pulses while it speaks. A verification panel slides in, and its fields fill in with masked values: "Date of birth ••/••/••••" and "ID •••• 1234".  
Voice Assistant: I'm sorry that happened, Mohammed. First I need to confirm it's you. Please tell me your date of birth and the last four digits of your ID.  
  
### Shot 8  0:35–0:38  Verified  
Visual: The panel's border turns green and a checkmark draws itself in.  
Voice Assistant: Thank you, you're verified.  
SFX: A success tick.  
  
### Shot 9  0:38–0:46  Blocking the cards  
Visual: Three bank cards fan out on screen. Each one flips over in turn and gets a red "BLOCKED" stamp.  
Voice Assistant: Blocking all your cards now… Done. All three cards are blocked. Nobody can use them.  
SFX: A stamp sound with each card.  
  
### Shot 10  0:46–0:50  Relief  
Visual: Pull back to Mohammed leaning back in his chair and exhaling. The colors warm up again and the music returns.  
  
### Shot 11  0:50–0:58  The punchline  
Visual: A thought bubble above Mohammed shows a new phone with a price tag. On the pause, the bubble switches to the three "BLOCKED" cards. Mohammed's smile freezes. Hold for one beat.  
Narrator (V.O.): There was just one thing Mohammed forgot: he needs a new phone… [pause] and he just cancelled every card he has.  
SFX: The music stops on the pause, then a single comic "bonk" or cricket chirp.  
  
### Shot 12  0:58–1:02  End card  
Visual: Fade to the navy background. Show the project logo, with the tagline below it.  
On-screen text: [Your project name]: Your bank, one voice away.  
  
## Notes for Claude Code  
Build each shot as its own scene or component, so a single shot can be retimed without touching the others.  
Use text-to-speech for the three voices: a warm storyteller for the Narrator, a younger and stressed voice for Mohammed, and a calm, clear voice for the Assistant.  
Sync the shot timings to the actual length of each voice clip rather than to the times above.  
Never show a real ID or card number on screen. Use masked values only.  
Before rendering the final video, render still frames of shots 3, 9 and 11 to check them, since those are the key moments.  