// RESONANCE object (Stage 5, RS-A): one struck resonating object, a bank of six ringing
// modes (modal synthesis, an artistic approximation, not an exact physical model).
// A short click and noise burst strikes the bank (DynKlank, SuperCollider help "DynKlank":
// Klank whose frequencies, amplitudes and decay times may change). Its material picks the
// mode ratios and how fast each mode dies:
//   material 0 Wood: dull, short, quick-fading upper modes (like a small bar);
//   material 1 Glass: bright, singing, upper modes ring nearly as long as the first;
//   material 2 Metal: inharmonic and clanging, long ring (like a small bell).
//   freq: Hz of the first mode; amp: 0-0.25 (bounded); pan: -1 to 1;
//   place 0-1: where it is struck (0 near the centre: warm, mostly the low modes;
//     1 near the edge: bright, every mode); decay: ring time multiplier 0.1-4 (1 as
//     built: wood 0.5 s, glass 3 s, metal 5 s for the first mode); bright 0-1: more
//     of the upper modes; damping 0-1: how much faster everything dies, upper modes first;
//   hard 0-1: soft mallet to hard stick (a duller or sharper strike); stiff 0-1: stretches
//     the modes apart (more inharmonic); harm 0-1: pulls them to a harmonic series;
//   noise 0-1: a longer hiss in the strike and a tick;
//   bow 0-1 (RS-B): continuous friction-like excitation (smoothed, band-limited noise with
//     a slow shimmer) that keeps the object singing while it is held; hold 0-1: stretches
//     every decay up to 200 times (Freeze: the ring goes on until the hold is released);
//     mod 0-1: slow random wobble of pitch and level (Modulation depth);
//   gate/release: closing the gate
//     (a damping press) fades the object over `release` seconds. It frees itself when
//     the ring has died away.
// Every parameter is smoothed or read at the strike; the output is soft-limited and
// bounded by `amp`, so nothing can run away. UGens: DynKlank, Impulse, Decay, WhiteNoise,
// LPF, HPF, EnvGen, Env.perc, Env.asr, Select, DetectSilence, LeakDC, Pan2.
SynthDef(\biome_res_modal, { |out = 0, gate = 1, freq = 220, amp = 0.05, pan = 0, material = 0,
		place = 0.3, decay = 1, bright = 0.5, damping = 0.3, hard = 0.6, stiff = 0.3,
		harm = 0, noise = 0.2, release = 0.15, bow = 0, hold = 0, mod = 0|
	var f, pl, br, da, dec, mat, ratios, amps, decays, wood, glass, metal, harmonic,
		woodDec, glassDec, metalDec, base, exc, burst, tick, sig, env, n, fm, bw, rub;
	f = freq.clip(30, 4000);
	fm = f * (1 + (LFNoise2.kr(0.6) * 0.006 * Lag.kr(mod.clip(0, 1), 0.3)));
	bw = Lag.kr(bow.clip(0, 1), 0.08);
	pl = place.clip(0, 1);
	br = bright.clip(0, 1);
	da = damping.clip(0, 1);
	mat = material.round.clip(0, 2);
	n = 6;
	wood = [1, 2.57, 4.6, 6.82, 9.4, 12.2];
	glass = [1, 2.32, 4.25, 6.63, 9.38, 12.5];
	metal = [1, 2.01, 2.38, 3.02, 4.15, 5.43];
	harmonic = [1, 2, 3, 4, 5, 6];
	woodDec = [1, 0.55, 0.35, 0.22, 0.14, 0.09];
	glassDec = [1, 0.9, 0.8, 0.65, 0.5, 0.4];
	metalDec = [1, 0.95, 0.85, 0.8, 0.6, 0.5];
	base = Select.kr(mat, [0.5, 3.0, 5.0]);
	ratios = n.collect { |k|
		var r, st;
		r = Select.kr(mat, [wood[k], glass[k], metal[k]]);
		r = r * (1 + (stiff.clip(0, 1) * 0.012 * r * r));
		r + (harm.clip(0, 1) * (harmonic[k] - r))
	};
	amps = n.collect { |k|
		var weight, tilt;
		weight = (1 / (k + 1)) ** ((1 - pl) * 1.6 + 0.3);
		tilt = 10 ** ((br - 1) * 1.5 * k / (n - 1));
		weight * tilt
	};
	dec = decay.clip(0.1, 4) * base * (1 - (da * 0.85)) * (1 + (Lag.kr(hold.clip(0, 1), 0.3) * 200));
	decays = n.collect { |k|
		var m;
		m = Select.kr(mat, [woodDec[k], glassDec[k], metalDec[k]]);
		(dec * m * (1 - (da * 0.6 * k / (n - 1)))).max(0.02)
	};
	burst = EnvGen.ar(Env.perc(0.0003, 0.002 + (noise.clip(0, 1) * 0.1)));
	exc = (Decay.ar(Impulse.ar(0), 0.0008 + ((1 - hard.clip(0, 1)) * 0.004))
		+ (WhiteNoise.ar * burst * 0.5));
	exc = LPF.ar(exc, hard.clip(0, 1).linexp(0, 1, 1200, 14000) * (0.5 + br));
	rub = LPF.ar(PinkNoise.ar, 2500) * bw * (0.6 + (0.4 * LFNoise1.kr(11).abs)) * 0.008;
	sig = DynKlank.ar(`[ratios.collect { |r| (r * fm).clip(20, 14000) },
		amps.collect { |a, k| a * ((ratios[k] * f) < 12000) }, decays], (exc * 0.02) + rub);
	sig = sig * (1 + (LFNoise2.kr(2.5) * 0.25 * Lag.kr(mod.clip(0, 1), 0.3)));
	tick = HPF.ar(WhiteNoise.ar, 5000) * EnvGen.ar(Env.perc(0.0005, 0.03)) * noise.clip(0, 1) * 0.05;
	sig = LeakDC.ar((sig * 3).tanh * 0.5 + tick);
	env = EnvGen.kr(Env.asr(0.001, 1, release.clip(0.02, 4), -3), gate, doneAction: 2);
	DetectSilence.ar(sig, 0.0005, 0.4, doneAction: 2);
	Out.ar(out, Pan2.ar(sig * env * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
