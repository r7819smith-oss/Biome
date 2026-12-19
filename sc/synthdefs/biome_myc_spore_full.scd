// MYCELIUM grain voice, FULL variant (0.10.6a1, MY-T3a). The plain voice (biome_myc_spore) is used
// while Grain shape, Hold, Grain drift and Pair are all off; this one is used when any is on, because
// the extra units cost DSP even when switched off. Everything else is as biome_myc_spore.
// `shape` (0-1): longer, softer grains (up to 2.5 times as long; the level stays even).
// `hold` (0/1): freezes the wander of the play spot where it is (the spray still blurs it a little);
// releasing it eases back over about 3 s. `gdrift` (0-1): the spot drifts slowly and smoothly
// (cycles of 20-60 s, bounded) instead of jumping. `pair` (0/1): a second layer of the same sound,
// an octave lower and read from another spot, that slowly swells and fades. All smoothed.
SynthDef(\biome_myc_spore_full, { |out = 0, gate = 1, buf = 0, freq = 261.63, amp = 0.05,
		bright = 0.5, pan = 0, rate = 8, grain = 0.15, spray = 0.4, position = 0.5,
		scatter = 0, attack = 2.0, release = 4.0, shape = 0, hold = 0, gdrift = 0, pair = 0|
	var ratio, dens, dur, sp, b, trig, pos, gpan, grate, sig, env, overlap, sc;
	var sh, gd, pa, wander, slowdrift, jump, sig2, trig2, pos2, overlap2;
	ratio = VarLag.kr((freq / 261.63).clip(0.25, 4), 1.5);
	dens = Lag.kr(rate.clip(1, 40), 1.0);
	sh = Lag.kr(shape.clip(0, 1), 1.5);
	gd = Lag.kr(gdrift.clip(0, 1), 2.0);
	pa = Lag.kr(pair.clip(0, 1), 2.0);
	dur = Lag.kr(grain.clip(0.02, 0.5), 1.0) * (1 + (sh * 1.5));
	sp = Lag.kr(spray.clip(0, 1), 1.0);
	sc = Lag.kr(scatter.clip(0, 1), 0.5);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	trig = Dust.kr(dens);
	wander = (LFNoise2.kr(0.03 + (sp * 0.2)) * sp * 0.5 * (1 - (gd * 0.5)))
		+ (((LFNoise2.kr(0.02) * 0.3) + (SinOsc.kr(1 / Rand(25, 60), Rand(0, 2pi)) * 0.15)) * gd);
	wander = Lag.kr(Gate.kr(wander, hold < 0.5), 3.0);        // Hold: the wander stays where it is
	jump = TRand.kr(0, 0.02 + (sp * 0.4), trig) * (1 - (gd * 0.7)) * (1 - (Lag.kr(hold.clip(0, 1), 1.0) * 0.8));
	pos = (Lag.kr(position.clip(0, 1), 1.0) + wander + jump).wrap(0, 1);
	gpan = (Lag.kr(pan.clip(-1, 1), 1.0) + TRand.kr(sp.neg * 0.6, sp * 0.6, trig)).clip(-1, 1);
	grate = ratio * (TRand.kr(-12, 12, trig) * sc.squared).midiratio;
	sig = GrainBuf.ar(2, trig, dur, buf, grate, pos, 2, gpan, -1, 32);
	overlap = (dens * dur).max(1);
	sig = sig * overlap.sqrt.reciprocal * 1.5;
	// the pair: no grains are triggered while it is off, so it costs very little then
	trig2 = Dust.kr(dens * 0.6 * (pa > 0.01));
	pos2 = (pos + 0.37).wrap(0, 1);
	overlap2 = (dens * 0.6 * dur).max(1);
	sig2 = GrainBuf.ar(2, trig2, dur * 1.3, buf, grate * 0.5, pos2, 2, gpan.neg, -1, 16);
	sig = sig + (sig2 * overlap2.sqrt.reciprocal * 1.5 * pa * LFNoise2.kr(0.03).range(0.25, 1));
	sig = LPF.ar(LeakDC.ar(sig), b.linexp(0, 1, 500, 14000));
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, sig * env * Lag.kr(amp.clip(0, 0.25), 0.5));
})
