// MYCELIUM Spore cloud organism (milestone SG-D): tiny grains of a sound from the sample
// library, scattered around the organism. GrainBuf (SuperCollider help "GrainBuf":
// numChannels, trigger, dur, sndbuf, rate, pos, interp, pan, envbufnum, maxGrains)
// reads a mono buffer, loaded whole by the sample bank (/b_allocReadChannel).
// `freq`: the organism's note; grains play at freq / 261.63 (the sound's own pitch is
// taken as middle C), clamped to two octaves either way. `rate`: grains a second
// (energy sets it). `grain`: grain length in seconds (longer with age). `motion` (Spore
// spread, 0-1): how far grains scatter through the sound and across the stereo field.
// `bright`: low-pass from dark to open. At most 32 grains at once; the level is
// compensated for overlap so density changes texture, not loudness. Writes to the
// private mix bus only; clamped and smoothed like the other species.
SynthDef(\biome_myc_spore, { |out = 0, gate = 1, buf = 0, freq = 261.63, amp = 0.05,
		bright = 0.5, pan = 0, rate = 8, grain = 0.15, motion = 0.4, attack = 2.0,
		release = 4.0|
	var ratio, dens, dur, m, b, trig, pos, gpan, sig, env, overlap;
	ratio = VarLag.kr((freq / 261.63).clip(0.25, 4), 1.5);
	dens = Lag.kr(rate.clip(1, 40), 1.0);
	dur = Lag.kr(grain.clip(0.02, 0.5), 1.0);
	m = Lag.kr(motion.clip(0, 1), 1.0);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	trig = Dust.kr(dens);
	pos = (LFNoise2.kr(0.03 + (m * 0.2)).range(0, 1)
		+ TRand.kr(0, 0.02 + (m * 0.4), trig)).wrap(0, 1);
	gpan = (Lag.kr(pan.clip(-1, 1), 1.0) + TRand.kr(m.neg * 0.6, m * 0.6, trig)).clip(-1, 1);
	sig = GrainBuf.ar(2, trig, dur, buf, ratio, pos, 2, gpan, -1, 32);
	overlap = (dens * dur).max(1);
	sig = LPF.ar(LeakDC.ar(sig), b.linexp(0, 1, 500, 14000)) * overlap.sqrt.reciprocal * 1.5;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, sig * env * Lag.kr(amp.clip(0, 0.25), 0.5));
})
