// LITE variant (0.10.5a2): the plain voice as it was before Warmth and the Layers, used while those are all 0.
// It costs about half as much DSP. biome_myc_mist.scd is the full voice used when any of them is on.
// MYCELIUM Mist organism (milestone 2B): filtered noise that breathes, centred on the
// organism's pitch. `bright` (0-1) widens the band and opens the upper band; `rate`
// sets how fast it breathes. Writes to the private mix bus only. Clamped and smoothed.
// `motion` (0-1, 2G follow-up): deeper, faster breathing and a filter that sweeps
// around the note (up to about an octave either way, gliding).
// Its own knobs (0.4.2, Roy's choice; 0-1): `air` adds a soft, airy hiss high above the
// note (0 = none, as before); `focus` narrows the band from a wide wash (0) to an
// almost whistling tone (1); 0.5 is as before. The level stays about the same.
SynthDef(\biome_myc_mist_lite, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, motion = 0.3, attack = 2.0, release = 4.0, air = 0, focus = 0.5|
	var f, b, noise, sig, env, breath, rq, m, sweep, ai, fo;
	ai = Lag.kr(air.clip(0, 1), 0.5);
	fo = Lag.kr(focus.clip(0, 1), 0.5);
	f = VarLag.kr(freq.clip(30, 2000), 1.5);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	m = Lag.kr(motion.clip(0, 1), 1.0);
	breath = LFNoise2.kr(Lag.kr(rate.clip(0.05, 8), 1) * (0.5 + (m * 1.5))).range(0.35 - (m * 0.3), 1);
	sweep = 2 ** (LFNoise2.kr(0.08 + (m * 0.4)) * m);    // filter centre, +/- one octave
	noise = PinkNoise.ar;
	rq = (b.linexp(0, 1, 0.02, 0.25) * fo.linexp(0, 1, 4, 0.25)).clip(0.004, 1);
	sig = Resonz.ar(noise, (f * 2 * sweep).clip(40, 12000), rq) * (rq ** -0.5) * 0.9;
	sig = sig + (Resonz.ar(noise, (f * 6 * sweep).clip(60, 12000), rq * 2) * (rq ** -0.5) * 0.35 * b);
	sig = sig + (BHiPass.ar(noise, (f * 8).clip(1500, 12000), 0.7) * ai * 0.12);
	sig = LeakDC.ar(sig) * breath * 6;    // narrow noise bands are quiet: made up here
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5),
		Lag.kr(pan.clip(-1, 1), 1.0) + (LFNoise2.kr(0.1) * 0.1)));
})
