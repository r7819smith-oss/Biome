// MYCELIUM Bloom organism (milestone 2D; spec species 5, "slowly evolving harmonic
// organisms"): a glassy cluster of slightly stretched partials, each swelling and
// fading on its own slow cycle, so the chord inside the note keeps opening and closing.
// `rate` sets how fast it evolves; `bright` lets the upper partials through.
// `motion` (0-1, 2G follow-up): the chord opens and closes faster, and each partial
// shimmers (a slight, slow detuning) and drifts across the stereo field.
// Its own knobs (0.4.2, Roy's choice; 0-1, 0.5 = as before): `chord`, the partials
// move from open fifths and octaves (0) through the glassy stretched set (0.5) to a
// dense, beating cluster (1), gliding; `unfold`, how slowly the chord opens and closes
// (a quarter to four times as slowly).
// `warm` (0-1, 0.10.4 MY-T1, Roy's tone principle; 0 = exactly as before): upper partials
// fade out above about 5 kHz (none past 9 kHz) and the top ones weigh less, the close
// cluster beats slowly (about 1 Hz at most, whatever the note), a quiet low body (sub-octave
// and a soft fifth below) sits under the top, and a soft low-pass and a 35 Hz high-pass
// finish it. Smoothed over 2 s.
// `hum` (0-1, 0.10.5 MY-T2; 0 = as before): a very quiet low undertone (an octave below, folded
// under about 300 Hz, with a soft fifth above it) that breathes on a 10-40 s cycle.
// Writes to the private mix bus only; clamped and smoothed.
SynthDef(\biome_myc_bloom, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.3, motion = 0.3, attack = 4.0, release = 4.0, chord = 0.5, unfold = 0.5, warm = 0, hum = 0|
	var f, b, speed, ratios, sig, env, m, wide, ch, open, glass, cluster, w, warmed, body, hm, hf, hmix;
	ch = Lag.kr(chord.clip(0, 1), 2.0);
	w = Lag.kr(warm.clip(0, 1), 2.0);
	f = VarLag.kr(freq.clip(30, 2000), 2.0);
	b = Lag.kr(bright.clip(0, 1), 1.5);
	m = Lag.kr(motion.clip(0, 1), 1.5);
	speed = Lag.kr(rate.clip(0.05, 8), 2) * (0.15 + (m * 0.85)) / Lag.kr(unfold.clip(0, 1), 1.0).linexp(0, 1, 0.25, 4);
	open = [1, 1.5, 2, 3, 4, 6];
	glass = [1, 2.003, 3.01, 4.04, 5.07, 6.12];
	cluster = [1, 1.059, 1.122, 1.189, 1.335, 2.0];
	// warm: the three close notes sit so near the root that they beat slowly (0.35, 0.7, 1.05 Hz at most)
	cluster = cluster.collect { |c, i|
		if((i >= 1) and: { i <= 3 }, { c + ((1 + ((c - 1).min(0.35 * i / f)) - c) * w) }, { c })
	};
	ratios = glass.collect { |g, i|
		Select.kr(ch > 0.5, [(open[i] * (1 - (ch * 2))) + (g * ch * 2),
			(g * (2 - (ch * 2))) + (cluster[i] * ((ch * 2) - 1))])
	};
	sig = Mix.fill(ratios.size, { |i|
		var swell = LFNoise2.kr(speed * Rand(0.6, 1.4)).range(0, 1).squared;
		var weight = if(i == 0, 1, b ** (i * (0.7 + (w * 0.5))));
		var pf = f * ratios[i];
		var ceiling = 1 - (w * (1 - (1 / (1 + ((pf / 5000) ** 4)))) );
		var shimmer = 1 + (LFNoise2.kr(0.3 + (m * 2)) * m * 0.004);
		SinOsc.ar((f * ratios[i] * shimmer).clip(20, 16000), Rand(0, 2pi)) * swell * weight * ceiling / (i + 1).sqrt
	});
	sig = sig * 0.6;
	hm = Lag.kr(hum.clip(0, 1), 2.0);
	hf = (f * 0.5).max(30);
	hf = hf * (2 ** ((hf / 300).max(1).log2.ceil.neg));      // folded below about 300 Hz
	hmix = ((SinOsc.ar(hf, Rand(0, 2pi)) * 0.7)
		+ (SinOsc.ar(hf * 1.5 * (1 + (LFNoise2.kr(0.05) * 0.002)), Rand(0, 2pi)) * 0.3))
		* LFNoise2.kr(0.04).range(0.35, 1) * 0.16 * hm;
	body = ((SinOsc.ar((f * 0.5).max(25), Rand(0, 2pi)) * 0.14) + (SinOsc.ar((f * 0.75).max(25), Rand(0, 2pi)) * 0.05))
		* LFNoise2.kr(0.05).range(0.6, 1);
	sig = (sig + (body * w) + hmix) / (1 + (w * 0.15));
	warmed = HPF.ar(LPF.ar(LPF.ar(sig, 5000), 5000), 35);
	sig = XFade2.ar(sig, warmed, (w * 2) - 1);
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	wide = 0.08 + (m * 0.3);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5),
		(Lag.kr(pan.clip(-1, 1), 1.0) + (LFNoise2.kr(0.07 + (m * 0.3)) * wide)).clip(-1, 1)));
})
