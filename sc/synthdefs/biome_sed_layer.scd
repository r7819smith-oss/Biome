// SEDIMENT playing layer (Stage 3, SD-B): a grain cloud that brings back one moment of
// the memory (biome_sed_memory's two mono buffers) or a fossil (SD-C, its own pair).
// GrainBuf (SuperCollider help "GrainBuf": numChannels, trigger, dur, sndbuf, rate, pos,
// interp, pan, envbufnum, maxGrains) reads each buffer with the same trigger and
// position, so left and right stay together.
//   start, span: the moment, as fractions of the memory (0-1): where it begins and how
//     long it is. The play point travels through it at `speed` and loops, so the
//     moment keeps sounding like itself; it never leaves the span except by scatter.
//   speed: playback speed and pitch together, 0.25-2 (1 = as recorded).
//   dir: direction, -1 to 1 (SD-D; SD-C Reverse sends it negative): grains and the
//     travel both follow it; Python keeps it at least 0.25 away from 0.
//   grain: grain length in seconds, 0.02-1 (clicks to long smears).
//   scatter: 0-1, how far grains jump from the play point (up to twice the span) and
//     how widely they spread across the stereo field.
//   density: grains a second, 2-40 (pressure raises it). The level is compensated for
//     overlap, so density changes texture, not loudness.
// SD-D shaping, all 0-1, smoothed:
//   erode: how worn the moment is (Erosion x its age): grains drop out (CoinGate), the
//     sound darkens (LPF 18 kHz down to about 540 Hz) and crumbles (coarser steps).
//   tone: 0.5 as recorded, lower darker (LPF), higher thinner (HPF). width: stereo width
//     (mid/side). move: slow wandering pan (LFNoise1). drift: slow pitch wander, up to
//     a semitone. sat: soft saturation (tanh). diffuse: allpass smear.
//   fb_bus: SEDIMENT's resample bus (the engine always sets it): the layer's output is
//     also written there for biome_sed_memory to feed back into the memory.
// SD-L2 loop crossfade:
//   xfade: 0-0.5, the part of the loop at its seam that is blended. Grains that start in
//     the last xfade of the loop (the first xfade when playing backwards) are shared
//     between two readers by chance, in equal power: one reads the loop as it is and fades
//     out, the other reads the sound just before the loop's start (just after its end,
//     backwards) and fades in, so at the seam the loop is already reading the sound that
//     leads into its start. The total number of grains stays the same, so the level does
//     too. 0 gives the old hard seam.
// SD-L3 moving loops (all slow, never stepped):
//   mode: 0 forward, 1 ping-pong (the play point goes to the end and back, no seam), 2
//     wander (the play point drifts about the loop on slow noise, a cycle of about 20 s).
//     Changing it moves where new grains read from; the grains already sounding finish.
//   tspeed: 0.02-2, how fast the play point travels through the loop, apart from `speed`
//     (which is pitch and travel together): slow, the same notes smear into a drone.
//     Smoothed over a second.
//   ldrift: 0-1, a slow wandering of the read position inside the loop (a cycle of about
//     25 s, up to 15% of the loop at 1), so a held loop evolves rather than repeating.
// At most 48 grains at once per channel. Writes to the private mix bus only; every
// value clamped and smoothed, like the other BIOME synths.
SynthDef(\biome_sed_layer, { |out = 0, fb_bus = 1000, gate = 1, bufl = 0, bufr = 0, start = 0,
		span = 0.01, speed = 1, dir = 1, grain = 0.15, scatter = 0.2, density = 10, amp = 0.05,
		pan = 0, attack = 0.03, release = 1.5, erode = 0, tone = 0.5, width = 1, move = 0,
		drift = 0, sat = 0, diffuse = 0, xfade = 0, mode = 0, tspeed = 1, ldrift = 0|
	var sp, dr, dur, dens, sc, trig, travel, pos, frames, gpan, l, r, m, s, sig, env, overlap,
		er, tn, wd, mv, df, st, g, ap, rate, xf, sd, rel, fwd, dist, zone, xx, pa, pb, pos2, trig2, u, ts, ld, md, q, wander, tri;
	er = Lag.kr(erode.clip(0, 1), 0.5);
	tn = Lag.kr(tone.clip(0, 1), 0.1);
	wd = Lag.kr(width.clip(0, 1), 0.1);
	mv = Lag.kr(move.clip(0, 1), 0.3);
	df = Lag.kr(drift.clip(0, 1), 0.3);
	st = Lag.kr(sat.clip(0, 1), 0.1);
	sp = Lag.kr(speed.clip(0.25, 2), 0.1);
	dr = Lag.kr(dir.clip(-1, 1), 0.1);
	rate = dr * sp * (2 ** (LFNoise1.kr(0.07) * df / 12));
	dur = Lag.kr(grain.clip(0.02, 1), 0.1);
	dens = Lag.kr(density.clip(2, 40), 0.1);
	sc = Lag.kr(scatter.clip(0, 1), 0.1);
	frames = BufFrames.kr(bufl).max(1);
	trig = Impulse.kr(dens) + (Dust.kr(dens * sc) * (sc > 0.05));
	trig = CoinGate.kr(1 - (er * 0.7), trig);
	ts = Lag.kr(tspeed.clip(0.02, 2), 1.0);
	ld = Lag.kr(ldrift.clip(0, 1), 1.0);
	md = mode.clip(0, 2).round;
	travel = Phasor.kr(0, rate * ts * (1 - ((md > 0.5) * (md < 1.5) * 0.5)) * BufSampleRate.kr(bufl)
		/ frames / ControlRate.ir / span.clip(0.0001, 1), 0, 1);
	tri = 1 - ((2 * travel) - 1).abs;
	wander = 0.5 + (0.45 * LFNoise1.kr(0.05 * ts * sp.abs.max(0.25)));
	q = Select.kr(md, [travel, tri, wander]);
	q = (q + (LFNoise1.kr(0.04) * ld * 0.15)).wrap(0, 1);
	pos = (start + (q * span.clip(0.0001, 1))
		+ (TRand.kr(-1, 1, trig) * sc.squared * span.clip(0.0001, 1) * 2)).wrap(0, 1);
	gpan = TRand.kr(sc.neg * 0.7, sc * 0.7, trig);
	xf = Lag.kr(xfade.clip(0, 0.5), 0.5);
	sd = span.clip(0.0001, 1);
	rel = (pos - start).wrap(0, 1) / sd;
	fwd = dr >= 0;
	dist = Select.kr(fwd, [rel, 1 - rel]);
	zone = (rel < 1) * (dist < xf) * (xf > 0.001);
	xx = (dist / xf.max(0.001)).clip(0, 1);
	pa = 1 - (zone * (1 - (xx * 0.5pi).sin.squared));
	pos2 = (pos + (Select.kr(fwd, [sd, sd.neg]))).wrap(0, 1);
	u = TRand.kr(0, 1, trig);
	trig2 = trig * (u >= pa) * (zone > 0);
	trig = trig * (u < pa);
	l = GrainBuf.ar(1, trig, dur, bufl, rate, pos, 2, 0, -1, 48)
		+ GrainBuf.ar(1, trig2, dur, bufl, rate, pos2, 2, 0, -1, 48);
	r = GrainBuf.ar(1, trig, dur, bufr, rate, pos, 2, 0, -1, 48)
		+ GrainBuf.ar(1, trig2, dur, bufr, rate, pos2, 2, 0, -1, 48);
	m = (l + r) * 0.5;
	s = (l - r) * 0.5 * wd;
	sig = Balance2.ar(m + s, m - s,
		(Lag.kr(pan.clip(-1, 1), 0.2) + gpan + (LFNoise1.kr(0.03 + (0.25 * mv)) * mv)).clip(-1, 1));
	overlap = (dens * dur).max(1);
	sig = LeakDC.ar(sig) * overlap.sqrt.reciprocal * 2.5;
	sig = sig.round(2 ** (-16 + (er * 10)));
	sig = LPF.ar(sig, (18000 * (0.03 ** er)).clip(300, 18000));
	sig = LPF.ar(sig, (20000 * (0.02 ** ((0.5 - tn).max(0) * 2))).clip(300, 20000));
	sig = HPF.ar(sig, (20 * (100 ** ((tn - 0.5).max(0) * 2))).clip(20, 2000));
	g = 1 + (st * 8);
	sig = (sig * g).tanh / g * (1 + (st * 2));
	ap = Lag.kr(diffuse.clip(0, 1), 0.2);
	sig = (sig * (1 - (ap * 0.6))) + (AllpassN.ar(AllpassN.ar(AllpassN.ar(sig, 0.05,
		[0.031, 0.037], ap * 2), 0.05, [0.017, 0.023], ap * 2), 0.05, [0.011, 0.013], ap * 2) * ap * 0.6);
	env = EnvGen.kr(Env.asr(attack.clip(0.005, 5), 1, release.clip(0.05, 8), [2, -3]), gate,
		doneAction: Done.freeSelf);
	sig = sig * env * Lag.kr(amp.clip(0, 0.25), 0.1);
	Out.ar(out, sig);
	Out.ar(fb_bus, sig);
})
