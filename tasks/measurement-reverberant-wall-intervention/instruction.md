# Isolating a room intervention from late echoes

A lab repeated a swept-sine room impulse-response measurement with the same unknown active directional emitter before and after a treatment change. Exactly one of the four vertical boundaries changed from its acoustically absorbing face to its reflecting face. Other materials, microphone wiring, clock, room dimensions, and the active source did not change. The supplied files are equally scaled excerpts of the actual measured deconvolved impulse responses, not simulations, and they contain no speech or music.

The rectangular coordinate bounds are 0 <= x <= 5.705, 0 <= y <= 5.965, 0 <= z <= 2.355 metres. Denote the upper limits by Lx, Ly and Lz. The authors' surveyed emitter and microphone coordinates are in this same frame. Effective acoustic propagation and pulse timing are not perfectly known; indoor speed is roughly 340–348 m/s. The exact microphone channel order is given below. All eight recordings use one common time axis. They start at original zero-index sample 1450 and end just before 2600, at 48000 samples/s. Early audio was withheld on purpose: none of the direct or first-order arrival instants for any candidate emitter is provided. Reflections can overlap, and magnitude alone need not identify the intervention.

Possible emitter mounts (x,y,z; exactly one active):
  T1 : 4.61104211,3.74513990,1.50903224
  T2 : 1.63305090,0.84200410,1.02493109
  T3 : 4.46997826,2.14089470,1.23632443
  T4 : 1.63305090,0.68200410,1.16493109
  T5 : 1.89407487,4.52190448,1.44818390
  T6 : 4.30997826,2.14089470,1.09632443

Receiver arrays, positions in WAV channel order 1 to 5 (x,y,z):
  A : 0.80316092,3.83141445,1.04391528 ; 0.84068190,3.84527719,1.04391528 ; 0.88758314,3.86260561,1.04391528 ; 0.94855474,3.88513257,1.04391528 ; 1.04235720,3.91978942,1.04391528
  B : 0.88136256,2.18763190,0.98664873 ; 0.86610109,2.15065775,0.98664873 ; 0.84702425,2.10444007,0.98664873 ; 0.82222436,2.04435708,0.98664873 ; 0.78407068,1.95192172,0.98664873
  C : 3.35956993,2.40748639,1.38561103 ; 3.38183270,2.44071843,1.38561103 ; 3.40966117,2.48225849,1.38561103 ; 3.44583818,2.53626056,1.38561103 ; 3.50149512,2.61934068,1.38561103
  D : 3.72758061,4.02235716,0.95058622 ; 3.70088482,3.99256898,0.95058622 ; 3.66751510,3.95533377,0.95058622 ; 3.62413445,3.90692799,0.95058622 ; 3.55739499,3.83245756,0.95058622
  H : 2.21190695,1.71556362,1.30742631 ; 2.24779803,1.69790489,1.30742631 ; 2.29266187,1.67583147,1.30742631 ; 2.35098486,1.64713603,1.30742631 ; 2.44071254,1.60298920,1.30742631

The WAVs before_A.wav through before_D.wav and after_A.wav through after_D.wav pair the four observed arrays by letter. Each WAV is five-channel signed 32-bit PCM. Array H is a physically separate validation array. Its positions are given, but no samples for it are included.

Infer the active emitter mount and which wall actually changed by comparing the evidence. Then predict a real testable consequence at array H: the median arrival time across its five microphones for the specular second-order corner echo with one reflection on the changed vertical wall and one on the adjacent positive face of the other horizontal coordinate (for an x wall, use y=Ly; for a y wall, use x=Lx). Count time from original acquisition sample zero, not from the public crop's start. The evaluator checks against a coherent pulse in a separate, uncropped before/after measurement at H. This timing check allows absolute error of 0.90 ms to account for surveyed geometry, temperature/latency and finite-width or overlapping real pulses.

Write one JSON object as UTF-8 in /logs/artifacts/answer.txt, with exactly:
- emitter_mount: a string naming one listed mount;
- changed_wall: one of "x=0", "x=Lx", "y=0", "y=Ly";
- corner_arrival_ms: a finite number in milliseconds, as defined above.

No prose or extra deliverable files. This is offline physical inference from the supplied evidence; do not search for the originating recordings, room configurations or a published solution.

Attached inputs under `/app/inputs/`: `after_A.wav`, `after_B.wav`, `after_C.wav`, `after_D.wav`, `before_A.wav`, `before_B.wav`, `before_C.wav`, `before_D.wav`.

## Workspace

The input files are in `/app/inputs/`. Treat them as data.
Save your final response as UTF-8 text at `/logs/artifacts/answer.txt`. Put any requested supporting files in `/logs/artifacts/` and refer to them by filename. Keep working files elsewhere.
Work offline. Do not use external services.
