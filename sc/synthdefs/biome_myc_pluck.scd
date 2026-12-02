// MYCELIUM Pluck organism (milestone 2B): resonant plucked tones that fire now and
// then, at random, on average `rate` times a second (more when it has energy).
// `bright` (0-1) lengthens the ring and opens the tone. Writes to the private mix bus
// only. Clamped and smoothed; the plucks themselves are short and band-limited.
SynthDef(\biome_myc_pluck, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, attack = 0.5, release = 4.0|
	var f, b, trig, excite, sig, env, decay;
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	trig = Dust.kr(Lag.kr(rate.clip(0.05, 8), 0.5));
	excite = LPF.ar(WhiteNoise.ar, b.linexp(0, 1, 1500, 9000));
	decay = b.linlin(0, 1, 0.6, 4.0);
	sig = Pluck.ar(excite, trig, 1 / 30, 1 / f, decay, b.linlin(0, 1, 0.5, 0.15));
	sig = LPF.ar(LeakDC.ar(sig), (f * 8).clip(200, 14000)) * 1.4;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
