// Sample audition and playback, whole file in memory (milestone SL-B), 2 channel(s).
// Plays buffer `buf` (loaded with /b_allocRead or /b_allocReadChannel) once, or looped,
// at its own sample rate (BufRateScale) times `rate`. Gated fade in and out; frees
// itself when the gate closes or the sound ends. Writes to the private mix bus only,
// so it passes the master and safety stage. Clamped and smoothed.
SynthDef(\biome_sample_play2, { |out = 0, buf = 0, gate = 1, amp = 0.2, rate = 1, pan = 0,
		loop = 0, attack = 0.02, release = 0.3|
	var sig, env;
	sig = PlayBuf.ar(2, buf, BufRateScale.kr(buf) * rate.clip(0.25, 4), loop: loop.clip(0, 1),
		doneAction: Done.freeSelf);
	sig = LeakDC.ar(sig);
	env = EnvGen.kr(Env.asr(attack.clip(0.005, 8), 1, release.clip(0.02, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Balance2.ar(sig[0], sig[1], Lag.kr(pan.clip(-1, 1), 0.2)) * env * Lag.kr(amp.clip(0, 0.5), 0.1));
})
