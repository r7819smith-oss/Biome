// SEDIMENT playing layer (Stage 3, SD-B): a grain cloud that brings back one moment of
// the memory (biome_sed_memory's two mono buffers) or a fossil (SD-C, its own pair). GrainBuf (SuperCollider help
// "GrainBuf": numChannels, trigger, dur, sndbuf, rate, pos, interp, pan, envbufnum,
// maxGrains) reads each buffer with the same trigger and position, so left and right
// stay together.
//   start, span: the moment, as fractions of the memory (0-1): where it begins and how
//     long it is. The play point travels through it at `speed` and loops, so the
//     moment keeps sounding like itself; it never leaves the span except by scatter.
//   speed: playback speed and pitch together, 0.25-2 (1 = as recorded).
//   dir: 1 forwards, -1 backwards (SD-C Reverse): grains and the travel both reverse.
//   grain: grain length in seconds, 0.02-1 (clicks to long smears).
//   scatter: 0-1, how far grains jump from the play point (up to twice the span) and
//     how widely they spread across the stereo field.
//   density: grains a second, 2-40 (pressure raises it). The level is compensated for
//     overlap, so density changes texture, not loudness.
// At most 48 grains at once per channel. Writes to the private mix bus only; every
// value clamped and smoothed, like the other BIOME synths.
SynthDef(\biome_sed_layer, { |out = 0, gate = 1, bufl = 0, bufr = 0, start = 0, span = 0.01,
		speed = 1, dir = 1, grain = 0.15, scatter = 0.2, density = 10, amp = 0.05, pan = 0,
		attack = 0.03, release = 1.5|
	var sp, dr, dur, dens, sc, trig, travel, pos, frames, gpan, l, r, sig, env, overlap;
	sp = Lag.kr(speed.clip(0.25, 2), 0.1);
	dr = (dir >= 0) * 2 - 1;
	dur = Lag.kr(grain.clip(0.02, 1), 0.1);
	dens = Lag.kr(density.clip(2, 40), 0.1);
	sc = Lag.kr(scatter.clip(0, 1), 0.1);
	frames = BufFrames.kr(bufl).max(1);
	trig = Impulse.kr(dens) + (Dust.kr(dens * sc) * (sc > 0.05));
	travel = Phasor.kr(0, dr * sp * BufSampleRate.kr(bufl) / frames / ControlRate.ir
		/ span.clip(0.0001, 1), 0, 1);
	pos = (start + (travel * span.clip(0.0001, 1))
		+ (TRand.kr(-1, 1, trig) * sc.squared * span.clip(0.0001, 1) * 2)).wrap(0, 1);
	gpan = TRand.kr(sc.neg * 0.7, sc * 0.7, trig);
	l = GrainBuf.ar(1, trig, dur, bufl, dr * sp, pos, 2, 0, -1, 48);
	r = GrainBuf.ar(1, trig, dur, bufr, dr * sp, pos, 2, 0, -1, 48);
	sig = Balance2.ar(l, r, (Lag.kr(pan.clip(-1, 1), 0.2) + gpan).clip(-1, 1));
	overlap = (dens * dur).max(1);
	sig = LeakDC.ar(sig) * overlap.sqrt.reciprocal * 2.5;
	env = EnvGen.kr(Env.asr(attack.clip(0.005, 5), 1, release.clip(0.05, 8), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, sig * env * Lag.kr(amp.clip(0, 0.25), 0.1));
})
