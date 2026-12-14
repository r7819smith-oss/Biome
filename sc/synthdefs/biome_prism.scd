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
//   g1-g8 0-4 (4 = +12 dB): each band's level, already combined with mute and solo by the instrument;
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
		s_sample = 1, s_live = 0, s_lens = 0, lens_bus = 0, s_lens2 = 0, lens_bus2 = 0,
		s_lens3 = 0, lens_bus3 = 0, s_lens4 = 0, lens_bus4 = 0, buf = 0, rate = 1, in_level = 0.5,
		amp = 0.7, shift = 0.5,
		g1 = 1, g2 = 1, g3 = 1, g4 = 1, g5 = 1, g6 = 1, g7 = 1, g8 = 1,
		p1 = 0, p2 = 0, p3 = 0, p4 = 0, p5 = 0, p6 = 0, p7 = 0, p8 = 0,
		tempo = 100, bus_base = 900, beat_bus = 90,
		act1 = 0, act2 = 0, act3 = 0, act4 = 0, act5 = 0, act6 = 0, act7 = 0, act8 = 0|
	var sample, live, src, n, ph, edge, mult, fc, rest, bands, split, lo, hi, gains, pans,
		inLevels, outLevels, outs, sum, env, sig, worked, beat, acts;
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
		+ (InFeedback.ar(lens_bus, 2) * (2 * in_level.clip(0, 1)) * Lag.kr(s_lens.clip(0, 1), 0.3))
		// 0.10.0: up to three more instruments heard at once (each its own lane bus)
		+ (InFeedback.ar(lens_bus2, 2) * (2 * in_level.clip(0, 1)) * Lag.kr(s_lens2.clip(0, 1), 0.3))
		+ (InFeedback.ar(lens_bus3, 2) * (2 * in_level.clip(0, 1)) * Lag.kr(s_lens3.clip(0, 1), 0.3))
		+ (InFeedback.ar(lens_bus4, 2) * (2 * in_level.clip(0, 1)) * Lag.kr(s_lens4.clip(0, 1), 0.3));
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

	// Operations (0.10.1a3): the processing of each band (Freeze, Stretch, Pitch shift, Smear,
	// Pulse, Scatter, Regenerate) is in biome_prism_band, one synth per band, which the
	// instrument pauses while its band is on Original. This synth writes each band's stereo
	// signal to the bus `bus_base + 2 * band` and reads the processed band back from
	// `bus_base + 16 + 2 * band`; `act1`-`act8` (0 or 1) say which bands are being processed
	// (the others pass straight through, delayed by the two blocks the round trip takes, and
	// softly clipped as the band synth's Original does).
	beat = Phasor.ar(0, tempo.clip(30, 240) / 60 / SampleRate.ir, 0, 4);     // four beats, then round
	Out.kr(beat_bus, A2K.kr(beat));
	acts = [act1, act2, act3, act4, act5, act6, act7, act8];
	worked = bands.collect { |b, i|
		var dry = DelayN.ar(b.tanh, 0.01, ControlDur.ir * 2);
		var wet = InFeedback.ar(bus_base + 16 + (2 * i), 2);
		Out.ar(bus_base + (2 * i), b);
		XFade2.ar(dry, wet, (Lag.kr(acts[i].clip(0, 1), 0.1) * 2) - 1)
	};

	gains = [g1, g2, g3, g4, g5, g6, g7, g8];
	pans = [p1, p2, p3, p4, p5, p6, p7, p8];
	inLevels = bands.collect { |b| Amplitude.kr((b[0] + b[1]) * 0.5, 0.01, 0.3) };
	outs = worked.collect { |b, i|
		var g = Lag.kr(gains[i].clip(0, 4), 0.05);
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
