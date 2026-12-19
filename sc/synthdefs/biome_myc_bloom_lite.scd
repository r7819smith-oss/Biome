// LITE variant (0.10.5a2): the plain voice as it was before Warmth and the Layers, used while those are all 0.
// It costs about half as much DSP. biome_myc_bloom.scd is the full voice used when any of them is on.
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
// Writes to the private mix bus only; clamped and smoothed.
SynthDef(\biome_myc_bloom_lite, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.3, motion = 0.3, attack = 4.0, release = 4.0, chord = 0.5, unfold = 0.5|
	var f, b, speed, ratios, sig, env, m, wide, ch, open, glass, cluster;
	ch = Lag.kr(chord.clip(0, 1), 2.0);
	f = VarLag.kr(freq.clip(30, 2000), 2.0);
	b = Lag.kr(bright.clip(0, 1), 1.5);
	m = Lag.kr(motion.clip(0, 1), 1.5);
	speed = Lag.kr(rate.clip(0.05, 8), 2) * (0.15 + (m * 0.85)) / Lag.kr(unfold.clip(0, 1), 1.0).linexp(0, 1, 0.25, 4);
	open = [1, 1.5, 2, 3, 4, 6];
	glass = [1, 2.003, 3.01, 4.04, 5.07, 6.12];
	cluster = [1, 1.059, 1.122, 1.189, 1.335, 2.0];
	ratios = glass.collect { |g, i|
		Select.kr(ch > 0.5, [(open[i] * (1 - (ch * 2))) + (g * ch * 2),
			(g * (2 - (ch * 2))) + (cluster[i] * ((ch * 2) - 1))])
	};
	sig = Mix.fill(ratios.size, { |i|
		var swell = LFNoise2.kr(speed * Rand(0.6, 1.4)).range(0, 1).squared;
		var weight = if(i == 0, 1, b ** (i * 0.7));
		var shimmer = 1 + (LFNoise2.kr(0.3 + (m * 2)) * m * 0.004);
		SinOsc.ar((f * ratios[i] * shimmer).clip(20, 16000), Rand(0, 2pi)) * swell * weight / (i + 1).sqrt
	});
	sig = sig * 0.6;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	wide = 0.08 + (m * 0.3);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5),
		(Lag.kr(pan.clip(-1, 1), 1.0) + (LFNoise2.kr(0.07 + (m * 0.3)) * wide)).clip(-1, 1)));
})
