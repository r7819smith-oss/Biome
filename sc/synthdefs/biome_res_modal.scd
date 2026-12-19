// RESONANCE object (Stage 5, RS-A to RS-C): one struck resonating object, a bank of six
// ringing modes (modal synthesis, an artistic approximation, not an exact physical model).
// A short click and noise burst strikes the bank (DynKlank, SuperCollider help "DynKlank":
// Klank whose frequencies, amplitudes and decay times may change). Its material picks the
// mode ratios and how fast each mode dies:
//   material 0 Wood: dull, short, quick-fading upper modes (like a small bar);
//   1 Glass: bright, singing, upper modes ring nearly as long as the first;
//   2 Metal: inharmonic and clanging, long ring (like a small bell);
//   3 Membrane (RS-C): a drum skin, the circular-membrane mode ratios 1, 1.59, 2.14, 2.30,
//     2.65, 2.92, medium ring, upper modes quick;
//   4 String (RS-C): near-harmonic, long singing ring (Stiffness stretches it);
//   5 Stone (RS-C): dense, dark and short, close-packed inharmonic modes.
//   freq: Hz of the first mode; amp: 0-0.25 (bounded); pan: -1 to 1;
//   place 0-1: where it is struck (0 near the centre: warm, mostly the low modes;
//     1 near the edge: bright, every mode); decay: ring time multiplier 0.1-4 (1 as
//     built, first mode: wood 0.5 s, glass 3 s, metal 5 s, membrane 0.9 s, string 2.5 s,
//     stone 0.8 s); bright 0-1: more of the upper modes; damping 0-1: how much faster
//     everything dies, upper modes first;
//   hard 0-1: soft mallet to hard stick (a duller or sharper strike); stiff 0-1: stretches
//     the modes apart (more inharmonic); harm 0-1: pulls them to a harmonic series;
//   noise 0-1: a longer hiss in the strike and a tick;
//   bow 0-1 (RS-B): continuous friction-like excitation (smoothed, band-limited noise with
//     a slow shimmer) that keeps the object singing while it is held; hold 0-1: stretches
//     every decay up to 200 times (Freeze: the ring goes on until the hold is released);
//     mod 0-1: slow random wobble of pitch and level (Modulation depth);
//   in_amt 0-1 (RS-C): how much of BIOME's live input (bus `in_bus`, after the input gain)
//     also excites this object, through a high-pass filter and a limiter, so the object
//     sings along with what comes in; 0 is off;
//   the second SynthDef, biome_res_modal_s, strikes with a slice of a library sound
//     instead of the click: buf (a mono buffer from the sample bank), start (0-1: where in
//     the sound), slen (0.03-1.5 s: how long the slice is), dry (0-1: how much of the
//     slice itself is also heard, as recorded, besides what it strikes into the object;
//     0 hears only the object ringing, which is why a speech slice then sounds like wood);
//   gate/release: closing the gate (a silencing press) fades the object over `release`
//     seconds. It frees itself when the ring has died away.
// Every parameter is smoothed or read at the strike; the output is soft-limited and
// bounded by `amp`, so nothing can run away. UGens: DynKlank, Impulse, Decay, WhiteNoise,
// PinkNoise, PlayBuf, In, Limiter, LPF, HPF, EnvGen, Env.perc, Env.asr, Select,
// DetectSilence, LeakDC, Pan2.
// gain 0-4 (RS-K1, 0.10.9a2) multiplies the output after amp: 1 is the sound as it was; Rhythm mode kits
// use 1.7 to 2.5 because their short, soft hits were quiet even with amp at its limit.
(
var make = { |name, mode|          // mode 0 click, 1 a library sample, 2 the live input
	SynthDef(name, { |out = 0, gate = 1, freq = 220, amp = 0.05, pan = 0, material = 0,
			place = 0.3, decay = 1, bright = 0.5, damping = 0.3, hard = 0.6, stiff = 0.3,
			harm = 0, noise = 0.2, release = 0.15, bow = 0, hold = 0, mod = 0,
			in_bus = 0, in_amt = 0, buf = 0, start = 0, slen = 0.3, dry = 0.7, gain = 1|
		var f, pl, br, da, dec, mat, ratios, amps, decays, harmonic, base, exc, burst, tick,
			sig, env, n, fm, bw, rub, live, modes, mults, slice, raw, heard;
		f = freq.clip(30, 4000);
		fm = f * (1 + (LFNoise2.kr(0.6) * 0.006 * Lag.kr(mod.clip(0, 1), 0.3)));
		bw = Lag.kr(bow.clip(0, 1), 0.08);
		pl = place.clip(0, 1);
		br = bright.clip(0, 1);
		da = damping.clip(0, 1);
		mat = material.round.clip(0, 5);
		n = 6;
		modes = [
			[1, 2.57, 4.6, 6.82, 9.4, 12.2],			// wood
			[1, 2.32, 4.25, 6.63, 9.38, 12.5],			// glass
			[1, 2.01, 2.38, 3.02, 4.15, 5.43],			// metal
			[1, 1.59, 2.14, 2.30, 2.65, 2.92],			// membrane
			[1, 2, 3, 4, 5, 6],							// string
			[1, 1.47, 2.09, 2.56, 3.18, 3.97]];			// stone
		mults = [
			[1, 0.55, 0.35, 0.22, 0.14, 0.09],
			[1, 0.9, 0.8, 0.65, 0.5, 0.4],
			[1, 0.95, 0.85, 0.8, 0.6, 0.5],
			[1, 0.7, 0.5, 0.4, 0.3, 0.22],
			[1, 0.8, 0.65, 0.5, 0.4, 0.3],
			[1, 0.6, 0.4, 0.3, 0.2, 0.15]];
		harmonic = [1, 2, 3, 4, 5, 6];
		base = Select.kr(mat, [0.5, 3.0, 5.0, 0.9, 2.5, 0.8]);
		ratios = n.collect { |k|
			var r;
			r = Select.kr(mat, modes.collect { |m| m[k] });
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
			m = Select.kr(mat, mults.collect { |x| x[k] });
			(dec * m * (1 - (da * 0.6 * k / (n - 1)))).max(0.02)
		};
		if (mode == 2) {
			// the live input (heard as it comes), let in for `slen` seconds by each strike: the
			// texture is shaped by the hits. It is heard dry (`dry`) and also rings the object.
			slice = EnvGen.ar(Env([0, 1, 1, 0], [0.003, slen.clip(0.03, 1.5), 0.03]));
			raw = HPF.ar(InFeedback.ar(in_bus, 2).sum * 0.5, 80) * slice * (2 * in_amt.clip(0, 1));
			heard = raw * dry.clip(0, 1);
			exc = raw * 4;
		} {
		if (mode == 1) {
			slice = EnvGen.ar(Env([0, 1, 1, 0], [0.003, slen.clip(0.03, 1.5), 0.03]));
			raw = PlayBuf.ar(1, buf, BufRateScale.kr(buf), Impulse.kr(0),
				start.clip(0, 1) * BufFrames.kr(buf) * 0.95, 0) * slice;
			heard = raw * dry.clip(0, 1);
			exc = raw * 4;
		} {
			heard = DC.ar(0);
			burst = EnvGen.ar(Env.perc(0.0003, 0.002 + (noise.clip(0, 1) * 0.1)));
			exc = (Decay.ar(Impulse.ar(0), 0.0008 + ((1 - hard.clip(0, 1)) * 0.004))
				+ (WhiteNoise.ar * burst * 0.5));
		}};
		exc = LPF.ar(exc, hard.clip(0, 1).linexp(0, 1, 1200, 14000) * (0.5 + br));
		rub = LPF.ar(PinkNoise.ar, 2500) * bw * (0.6 + (0.4 * LFNoise1.kr(11).abs)) * 0.008;
		live = Limiter.ar(HPF.ar(InFeedback.ar(in_bus, 2).sum * 0.5, 80) * Lag.kr(in_amt.clip(0, 1), 0.2) * 0.04,
			0.2, 0.01) * (if (mode == 2) { 0 } { 1 });      // (mode 2 has the window instead)
		sig = DynKlank.ar(`[ratios.collect { |r| (r * fm).clip(20, 14000) },
			amps.collect { |a, k| a * ((ratios[k] * f) < 12000) }, decays], (exc * 0.02) + rub + live);
		sig = sig * (1 + (LFNoise2.kr(2.5) * 0.25 * Lag.kr(mod.clip(0, 1), 0.3)));
		tick = HPF.ar(WhiteNoise.ar, 5000) * EnvGen.ar(Env.perc(0.0005, 0.03)) * noise.clip(0, 1) * 0.05;
		sig = LeakDC.ar((sig * 3).tanh * 0.5 + tick + (heard * 1.8));
		env = EnvGen.kr(Env.asr(0.001, 1, release.clip(0.02, 4), -3), gate, doneAction: 2);
		DetectSilence.ar(sig, 0.0005, 0.4, doneAction: 2);
		Out.ar(out, Pan2.ar(sig * env * amp.clip(0, 0.25) * gain.clip(0, 4), pan.clip(-1, 1)));
	})
};
[make.(\biome_res_modal, 0), make.(\biome_res_modal_s, 1), make.(\biome_res_modal_i, 2)]
)
