HeadTracker: webcam head tracking for OpenTrack and Euro Truck Simulator 2

BUILD (once, in a web browser, no Python on your PC)
1. Create a repository on github.com and upload everything from this ZIP,
   including the .github folder. (If it is missing after upload, use
   Add file > Create new file, name it .github/workflows/build.yml, paste it in.)
2. Open the Actions tab > Build Windows EXE > wait for the green check.
3. Open that run and download HeadTracker-Portable and HeadTracker-Installer.
4. Portable: extract anywhere, run HeadTracker.exe. Keep the _internal folder beside it.

OPENTRACK
1. Input: "UDP over network". In its settings, port 4242.
2. Output: "freetrack 2.0 Enhanced" (protocol: both FreeTrack and TrackIR).
3. Press Start in OpenTrack.
4. In HeadTracker press Start, look at the screen, press Center.

ETS2
1. Start OpenTrack before the game.
2. In Options, make sure TrackIR / head tracking is enabled, then drive in cabin view.
3. Wrong direction: tick that axis under Invert. Jittery: raise Smoothing.

CAMERA PROBLEMS
Windows Settings > Privacy & security > Camera: allow desktop apps.
Close Zoom, Discord and other camera apps, or try camera number 1 or 2.

The EXE is unsigned, so Windows SmartScreen may warn you.
