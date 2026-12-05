// Sample trimming (SP-C), 2 channel(s): loops buffer `buf` between frames `start` and
// `end` so the region can be heard while its ends are moved. BufRd with a Phasor at the
// buffer's own rate; a 5 ms fade at each end of the region so the loop point does not
// click. start and end may change while it plays (the Phasor wraps into the new region).
// Gated fade in and out; frees itself when the gate closes. Writes to the private mix bus
// only, so it passes the master and safety stage. Clamped and smoothed.
SynthDef(\biome_trim_loop2, { |out = 0, buf = 0, gate = 1, amp = 0.2, start = 0, end = 48000,
		attack = 0.02, release = 0.3|
	var frames, s, e, ph, fade, edge, sig, env;
	frames = BufFrames.kr(buf);
	s = start.clip(0, (frames - 64).max(0));
	e = end.clip(s + 64, frames);
	ph = Phasor.ar(0, BufRateScale.kr(buf), s, e, s);
	fade = (BufSampleRate.kr(buf) * 0.005).max(1);
	edge = ((ph - s) / fade).clip(0, 1) * ((e - ph) / fade).clip(0, 1);
	sig = LeakDC.ar(BufRd.ar(2, buf, ph, 1, 2)) * edge;
	env = EnvGen.kr(Env.asr(attack.clip(0.005, 8), 1, release.clip(0.02, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Balance2.ar(sig[0], sig[1], 0) * env * Lag.kr(amp.clip(0, 0.5), 0.1));
})
