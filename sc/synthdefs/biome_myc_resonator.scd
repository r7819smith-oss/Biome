// MYCELIUM Resonator organism (milestone SG-E): a short piece of a sound from the
// sample library strikes a set of tuned resonators (Klank, SuperCollider help "Klank":
// specificationsArrayRef, input, freqscale, freqoffset, decayscale), pitched to the
// organism's note like the other species. Each strike plays a short random slice of
// the mono buffer (PlayBuf, loaded whole by the sample bank) through a percussive
// envelope. `rate`: strikes a second (energy and Resonator strikes set it). `bright`
// (0-1): a brighter, longer strike and a longer ring. Five partials, slightly
// inharmonic, like a small bell or bar. Writes to the private mix bus only; clamped,
// band-limited and softly limited, like the other species.
SynthDef(\biome_myc_resonator, { |out = 0, gate = 1, buf = 0, freq = 220, amp = 0.05,
		bright = 0.5, pan = 0, rate = 0.5, attack = 0.3, release = 4.0|
	var f, b, trig, start, strike, exc, sig, env, ring;
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	trig = Dust.kr(Lag.kr(rate.clip(0.05, 8), 0.5));
	start = TRand.kr(0, BufFrames.kr(buf) * 0.9, trig);
	strike = EnvGen.ar(Env.perc(0.002, b.linlin(0, 1, 0.03, 0.12)), trig);
	exc = PlayBuf.ar(1, buf, BufRateScale.kr(buf), trig, start, 0) * strike;
	exc = LPF.ar(exc, b.linexp(0, 1, 900, 9000)) * 0.075;
	ring = b.linlin(0, 1, 0.8, 3.0);
	sig = Klank.ar(`[[1, 2.01, 3.03, 4.17, 5.43], [1, 0.5, 0.35, 0.22, 0.15],
		[1, 0.8, 0.6, 0.45, 0.3]], exc, f, 0, ring);
	sig = (LPF.ar(LeakDC.ar(sig), (f * 10).clip(300, 15000)) * 4).tanh * 0.5;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
