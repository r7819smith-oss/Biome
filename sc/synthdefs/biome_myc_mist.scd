// MYCELIUM Mist organism (milestone 2B): filtered noise that breathes, centred on the
// organism's pitch. `bright` (0-1) widens the band and opens the upper band; `rate`
// sets how fast it breathes. Writes to the private mix bus only. Clamped and smoothed.
// `motion` (0-1, 2G follow-up): deeper, faster breathing and a filter that sweeps
// around the note (up to about an octave either way, gliding).
// Its own knobs (0.4.2, Roy's choice; 0-1): `air` adds a soft, airy hiss high above the
// note (0 = none, as before); `focus` narrows the band from a wide wash (0) to an
// almost whistling tone (1); 0.5 is as before. The level stays about the same.
// `warm` (0-1, 0.10.4 MY-T1; 0 = exactly as before): the band cannot get narrower than a
// floor that rises with the pitch (no whistling), and a soft low-pass near 5 kHz and a 35 Hz
// high-pass finish it, so Air stays a haze. Smoothed over 2 s.
// `hum` (0-1, 0.10.5 MY-T2): a very quiet low undertone under the note (as in Drone and Bloom).
// `mbody` (0-1): a second, wider band that drifts slowly a little below or above the first.
// `haze` (0-1): softens the top (blends a 2.5 kHz low-pass in). `grit` (0-1): a little soft dust,
// kept under about 3.5 kHz. All 0 = as before.
SynthDef(\biome_myc_mist, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, motion = 0.3, attack = 2.0, release = 4.0, air = 0, focus = 0.5, warm = 0, hum = 0, mbody = 0, haze = 0, grit = 0|
	var f, b, noise, sig, env, breath, rq, m, sweep, ai, fo, w, floor, warmed, hm, hf, hmix, mb, hz, gr, body2, dust;
	w = Lag.kr(warm.clip(0, 1), 2.0);
	ai = Lag.kr(air.clip(0, 1), 0.5);
	fo = Lag.kr(focus.clip(0, 1), 0.5);
	f = VarLag.kr(freq.clip(30, 2000), 1.5);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	m = Lag.kr(motion.clip(0, 1), 1.0);
	breath = LFNoise2.kr(Lag.kr(rate.clip(0.05, 8), 1) * (0.5 + (m * 1.5))).range(0.35 - (m * 0.3), 1);
	sweep = 2 ** (LFNoise2.kr(0.08 + (m * 0.4)) * m);    // filter centre, +/- one octave
	noise = PinkNoise.ar;
	rq = (b.linexp(0, 1, 0.02, 0.25) * fo.linexp(0, 1, 4, 0.25)).clip(0.004, 1);
	floor = 0.004 + (w * (((f / 400).clip(0.25, 1) * 0.05) - 0.004));
	rq = rq.max(floor);
	sig = Resonz.ar(noise, (f * 2 * sweep).clip(40, 12000), rq) * (rq ** -0.5) * 0.9;
	sig = sig + (Resonz.ar(noise, (f * 6 * sweep).clip(60, 12000), rq * 2) * (rq ** -0.5) * 0.35 * b);
	sig = sig + (BHiPass.ar(noise, (f * 8).clip(1500, 12000), 0.7) * ai * 0.12);
	mb = Lag.kr(mbody.clip(0, 1), 2.0);
	hz = Lag.kr(haze.clip(0, 1), 1.0);
	gr = Lag.kr(grit.clip(0, 1), 1.0);
	body2 = Resonz.ar(PinkNoise.ar, (f * 2 * sweep * (2 ** (LFNoise2.kr(0.03) * 0.4))).clip(40, 5000), (rq * 2).max(0.06))
		* ((rq * 2).max(0.06) ** -0.5) * 0.6 * mb * LFNoise2.kr(0.05).range(0.4, 1);
	sig = sig + body2;
	hm = Lag.kr(hum.clip(0, 1), 2.0);
	hf = (f * 0.5).max(30);
	hf = hf * (2 ** ((hf / 300).max(1).log2.ceil.neg));      // folded below about 300 Hz
	hmix = ((SinOsc.ar(hf, Rand(0, 2pi)) * 0.7)
		+ (SinOsc.ar(hf * 1.5 * (1 + (LFNoise2.kr(0.05) * 0.002)), Rand(0, 2pi)) * 0.3))
		* LFNoise2.kr(0.04).range(0.35, 1) * 0.16 * hm;
	sig = LeakDC.ar(sig) * breath * 6;    // narrow noise bands are quiet: made up here
	dust = LPF.ar(HPF.ar(Dust2.ar(10 + (gr * 30)), 400), 3500) * gr * 0.3 * breath;
	sig = sig + hmix + dust;
	sig = XFade2.ar(sig, LPF.ar(LPF.ar(sig, 2500), 2500), (hz * 2) - 1);
	warmed = HPF.ar(LPF.ar(LPF.ar(sig, 5000), 5000), 35);
	sig = XFade2.ar(sig, warmed, (w * 2) - 1);
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5),
		Lag.kr(pan.clip(-1, 1), 1.0) + (LFNoise2.kr(0.1) * 0.1)));
})
