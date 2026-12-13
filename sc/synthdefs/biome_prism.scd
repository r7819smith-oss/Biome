// PRISM (Stage 6, milestone PR-A, 0.9.0a1): a source split into eight frequency bands, each
// with its own level, position and meters. With every band at full level and centred, the
// bands add back to the source (a flat sum, only the phase is rotated, which is inaudible).
// Sources: a looped library sound (`buf`, a mono buffer from the sample bank), BIOME's live
// input (bus `in_bus`, already after the input gain) and an instrument's lane bus.
//   s_sample, s_live, s_lens 0/1: which sources are on (a looped library sound, the line in,
//   and from PR-D the instrument PRISM listens to on bus `lens_bus`); they add, each fading
//   over 0.3 s; buf; rate 0.25-2 (sample speed); in_level 0-1 (0.5 is unity; the sample and
//   the line in are brought up to twice that, no more); amp 0-1 (output level);
//   shift 0-1 (0.5 as the spec's bands; moves every crossover down or up one octave);
//   g1-g8 0-1: each band's level, already combined with mute and solo by the instrument;
//   p1-p8 -1..1: each band's stereo position (0 leaves the source's own stereo image as it
//     is; moving a band away from the centre places it);
//   gate/attack/release: the fade in and out; the synth frees itself on release.
// Reply '/biome/prism': eight band levels of the source then eight of the output (0-1,
// envelope followers), 20 times a second.
// Crossovers (Linkwitz-Riley, two Butterworth low-pass or high-pass in series: LPF and HPF
// are SuperCollider's 2nd-order Butterworth), split from the top down: each split sends
// its high part to a band and its low part on. A band is then passed through all-pass
// filters (BAllPass, Q 0.707) at the crossovers below the one that made it, so that all
// eight bands have the same phase and sum flat (Linkwitz-Riley crossovers sum to an
// all-pass of this kind). Bounded: levels are clipped to 0-1, the sum passes a limiter.
// UGens: InFeedback, BufRd with Phasor, LPF, HPF, BAllPass, Amplitude, Pan2, XFade2,
// Limiter, LeakDC, Sanitize, SendReply, EnvGen (SuperCollider help).
SynthDef(\biome_prism, { |out = 0, gate = 1, in_bus = 0, clock_bus = 0, attack = 0.5, release = 1.0,
		s_sample = 1, s_live = 0, s_lens = 0, lens_bus = 0, buf = 0, rate = 1, in_level = 0.5,
		amp = 0.7, shift = 0.5,
		g1 = 1, g2 = 1, g3 = 1, g4 = 1, g5 = 1, g6 = 1, g7 = 1, g8 = 1,
		p1 = 0, p2 = 0, p3 = 0, p4 = 0, p5 = 0, p6 = 0, p7 = 0, p8 = 0,
		op1 = 0, op2 = 0, op3 = 0, op4 = 0, op5 = 0, op6 = 0, op7 = 0, op8 = 0,
		it1 = 0.5, it2 = 0.5, it3 = 0.5, it4 = 0.5, it5 = 0.5, it6 = 0.5, it7 = 0.5, it8 = 0.5|
	var sample, live, src, n, ph, edge, mult, fc, rest, bands, split, lo, hi, gains, pans,
		inLevels, outLevels, outs, sum, env, sig, ops, its, worked;
	n = BufFrames.kr(buf);
	ph = Phasor.ar(0, rate.clip(0.25, 2) * BufRateScale.kr(buf), 0, n.max(1));
	// the ends of the loop fade over 20 ms so the join does not click
	edge = (min(ph, n - ph) / (0.02 * SampleRate.ir)).clip(0, 1);
	edge = sin(edge * 0.5pi);
	sample = BufRd.ar(1, buf, ph, 0, 2) * edge;
	sample = (sample * 2 * in_level.clip(0, 1)) ! 2;
	// InFeedback, not In: BIOME's input stage writes this bus later in the node order than
	// the sources group this synth runs in, and In.ar returns silence for a bus that has not
	// been written yet this block (0.9.0a1 heard nothing from the line in). The delay is one
	// block (64 samples, about 1.3 ms).
	live = InFeedback.ar(in_bus, 2) * (2 * in_level.clip(0, 1));
	// each source is its own switch (Roy: line in alone, line in with an instrument, or an
	// instrument alone); they add, and the limiter at the end keeps the sum safe
	src = (sample * Lag.kr(s_sample.clip(0, 1), 0.3)) + (live * Lag.kr(s_live.clip(0, 1), 0.3))
		+ (InFeedback.ar(lens_bus, 2) * Lag.kr(s_lens.clip(0, 1), 0.3));
	src = LeakDC.ar(Sanitize.ar(src), 0.9995);          // DC blocker with its corner near 4 Hz

	// the seven crossovers, in Hz, moved together by `shift` (one octave down to one up)
	mult = 2 ** ((Lag.kr(shift.clip(0, 1), 0.2) - 0.5) * 2);
	fc = [80, 160, 320, 640, 1250, 2500, 5000].collect { |f| (f * mult).clip(30, 18000) };
	split = { |s, f| [LPF.ar(LPF.ar(s, f), f), HPF.ar(HPF.ar(s, f), f)] };
	bands = Array.newClear(8);
	rest = src;
	(6..0).do { |i|
		var pair = split.(rest, fc[i]);
		bands[i + 1] = pair[1];
		rest = pair[0];
	};
	bands[0] = rest;
	// bring every band to the same phase: band b (made at crossover b-1) passes the
	// all-pass of each crossover below that one (b-2 down to 0)
	(2..7).do { |b|
		(b - 2..0).do { |i| bands[b] = BAllPass.ar(bands[b], fc[i], 1.4142) };
	};

	// Operations (PR-B), one per band: 0 Original, 1 Freeze, 2 Stretch, 3 Pitch shift (4-7 are
	// for later and pass the band through). `it` 0-1 is the intensity (the pad's pressure).
	// Every band always has the same chain (a four-second ring buffer being written, a
	// granular reader and a spectral freezer), so the cost does not depend on the settings.
	ops = [op1, op2, op3, op4, op5, op6, op7, op8];
	its = [it1, it2, it3, it4, it5, it6, it7, it8];
	worked = bands.collect { |b, i|
		var m = (b[0] + b[1]) * 0.5;
		var op = ops[i].round.clip(0, 7);
		var it = Lag.kr(its[i].clip(0, 1), 0.05);
		var isFrz = (op |==| 1), isStr = (op |==| 2), isPch = (op |==| 3);
		var n = 262144;                                     // frames of the ring buffer
		var lb = LocalBuf(n, 1).clear;
		var wp = Phasor.ar(0, 1, 0, n);
		var wr = BufWr.ar(m, lb, wp);
		// Stretch: the reader follows the writer more slowly (1 down to a sixteenth); how far
		// it has fallen behind grows until three seconds, then it starts again near live.
		// Pitch shift: the grains are read faster or slower (it 0.5 is no shift, 1 is an octave up).
		var r = 1 + (isStr * ((1 / (1 + (it * 15))) - 1));
		var fs = 2 ** (isPch * ((it - 0.5) * 2));
		var reset = HPZ1.kr(op).abs > 0;
		var lag = Phasor.ar(K2A.ar(reset), (1 - r) / SampleRate.ir, 0, 3.0);
		var ptr = (wp - ((0.35 + lag) * SampleRate.ir)).wrap(0, n) / n;
		var raw = Warp1.ar(1, lb, ptr, fs, 0.1, -1, 4, 0.1, 2);
		// Warp1's level depends on how alike its overlapping grains are (a steady tone adds up,
		// noise does not), so it is brought to the level of the sound it is reading, measured (RMS)
		// from the ring buffer at the same place (limited to a quarter and eight times).
		var ref = Lag.kr(A2K.kr(BufRd.ar(1, lb, ptr * n, 0, 1).squared), 0.2).sqrt;
		var got = Lag.kr(A2K.kr(raw.squared), 0.2).sqrt;
		var g = raw * Lag.kr((ref / (got + 0.0001)).clip(0.25, 8), 0.1);
		// Freeze: an FFT whose magnitudes are held, with the phases re-scrambled each frame so
		// the held sound is a steady tone, not a stutter.
		var ch = FFT(LocalBuf(2048), m, 0.5, 1);
		var ch2 = PV_MagFreeze(ch, isFrz * (it > 0.02));
		var ch3 = PV_Diffuser(ch2, Impulse.kr(35));
		var f = IFFT(ch3, 1);
		var wF = Lag.kr(isFrz * (it * 8).clip(0, 1), 0.1);
		var wG = Lag.kr((isStr * (it * 8).clip(0, 1)) + (isPch * (((it - 0.5).abs * 16).clip(0, 1))), 0.1);
		(b * (1 - wF - wG)) + ((((f * 2.2) * wF) + (g * wG)) ! 2)
	};

	gains = [g1, g2, g3, g4, g5, g6, g7, g8];
	pans = [p1, p2, p3, p4, p5, p6, p7, p8];
	inLevels = bands.collect { |b| Amplitude.kr((b[0] + b[1]) * 0.5, 0.01, 0.3) };
	outs = worked.collect { |b, i|
		var g = Lag.kr(gains[i].clip(0, 1), 0.05);
		var p = Lag.kr(pans[i].clip(-1, 1), 0.1);
		var m = (b[0] + b[1]) * 0.5;
		var placed = Pan2.ar(m, p);
		// from the source's own image (centred) to the band placed as a point (off centre)
		var x = XFade2.ar(b, placed, ((p.abs * 4).clip(0, 1) * 2) - 1);
		x * g;
	};
	outLevels = outs.collect { |o| Amplitude.kr((o[0] + o[1]) * 0.5, 0.01, 0.3) };
	SendReply.kr(Impulse.kr(20), '/biome/prism', (inLevels ++ outLevels).collect { |l| A2K.kr(l.clip(0, 1)) }.flat);
	sum = outs.sum * Lag.kr(amp.clip(0, 1), 0.05);
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.05, 30)), gate, doneAction: 2);
	sig = Limiter.ar(Sanitize.ar(sum), 0.9, 0.01) * env;
	Out.ar(out, sig);
})
