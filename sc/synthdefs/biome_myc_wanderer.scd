// MYCELIUM Wanderer organism (milestone SG-E): plays a field recording from a slowly
// drifting point, "like a creature moving through it" (the second-growth plan Roy
// approved). Long overlapping grains (GrainBuf, SuperCollider help "GrainBuf": four a
// second, one second each, Hann windows) read a mono buffer loaded whole by the sample
// bank, so the sound stays smooth as the point moves. `motion` (Wanderer drift, 0-1):
// how fast the point travels through the recording (0 = it lingers in one place, 1 =
// close to real time). `rate`: how fast the point wanders around its path. `freq`: the
// organism's note; the recording plays at freq / 261.63, clamped to an octave either
// way. `bright`: low-pass from dark to open. Writes to the private mix bus only;
// clamped and smoothed like the other species.
SynthDef(\biome_myc_wanderer, { |out = 0, gate = 1, buf = 0, freq = 261.63, amp = 0.05,
		bright = 0.5, pan = 0, rate = 0.1, motion = 0.3, attack = 3.0, release = 4.0|
	var ratio, m, b, trig, travel, pos, gpan, sig, env;
	ratio = VarLag.kr((freq / 261.63).clip(0.5, 2), 2.0);
	m = Lag.kr(motion.clip(0, 1), 2.0);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	trig = Impulse.kr(4);
	travel = Phasor.kr(0, m.squared / BufDur.kr(buf).max(0.1) / ControlRate.ir, 0, 1);
	pos = (travel + (LFNoise2.kr(rate.clip(0.01, 2)) * 0.04)).wrap(0, 1);
	gpan = (Lag.kr(pan.clip(-1, 1), 1.0) + TRand.kr(-0.15, 0.15, trig)).clip(-1, 1);
	sig = GrainBuf.ar(2, trig, 1.0, buf, ratio, pos, 2, gpan, -1, 8);
	sig = LPF.ar(LeakDC.ar(sig), b.linexp(0, 1, 700, 15000)) * 1.0;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, sig * env * Lag.kr(amp.clip(0, 0.25), 0.5));
})
