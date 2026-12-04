// MYCELIUM Pluck organism (milestone 2B): resonant plucked tones that fire now and
// then, at random, on average `rate` times a second (more when it has energy).
// `bright` (0-1) lengthens the ring and opens the tone. Writes to the private mix bus
// only. Clamped and smoothed; the plucks themselves are short and band-limited.
// Its own knobs (0.4.2, Roy's choice; 0-1, 0.5 = as before): `ring`, how long each
// pluck rings (a quarter to four times); `body`, from a dark, muted string to a bright
// one; `echo` (0 = none, as before), a soft repeat of each pluck (CombC, its delay time
// a little different for each organism, at most 4 seconds of tail).
SynthDef(\biome_myc_pluck, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, attack = 0.5, release = 4.0, ring = 0.5, body = 0.5, echo = 0|
	var f, b, trig, excite, sig, env, decay, ri, bo, ec;
	ri = Lag.kr(ring.clip(0, 1), 0.3);
	bo = Lag.kr(body.clip(0, 1), 0.3);
	ec = Lag.kr(echo.clip(0, 1), 0.5);
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	trig = Dust.kr(Lag.kr(rate.clip(0.05, 8), 0.5));
	excite = LPF.ar(WhiteNoise.ar, (b.linexp(0, 1, 1500, 9000) * bo.linexp(0, 1, 0.35, 2.8)).clip(300, 16000));
	decay = (b.linlin(0, 1, 0.6, 4.0) * ri.linexp(0, 1, 0.25, 4)).clip(0.1, 12);
	sig = Pluck.ar(excite, trig, 1 / 30, 1 / f, decay,
		(b.linlin(0, 1, 0.5, 0.15) + ((0.5 - bo) * 0.5)).clip(0.03, 0.85));
	sig = LPF.ar(LeakDC.ar(sig), (f * 8 * bo.linexp(0, 1, 0.5, 2)).clip(200, 16000)) * 1.4;
	sig = sig * (bo.linlin(0, 1, 1.2, 0.7) / 0.95) / (ri.linlin(0, 1, 0.9, 1.25) / 1.075);   // evened out; 1 at 0.5
	sig = (sig + (CombC.ar(sig, 0.5, Rand(0.22, 0.42), ec.linlin(0, 1, 0.5, 4)) * ec * 0.45)) / (1 + (ec * 0.4));
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
