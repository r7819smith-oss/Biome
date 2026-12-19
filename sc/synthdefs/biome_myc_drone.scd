// MYCELIUM Drone organism (milestone 2B): soft sine and additive tones that change
// slowly. `bright` (0-1, from the organism's energy) adds upper partials; a slow
// random drift makes each organism breathe. Writes to the private mix bus only.
// Every control is clamped and smoothed so changes never click.
// `motion` (0-1, 2G follow-up, Roy: activity did little) sets how much it moves: deeper
// and faster pitch wobble, wider beating and a stronger slow swell.
// Its own knobs (0.4.2, Roy's choice; all 0-1, 0 = as before): `shimmer` adds a glow of
// a fifth and two octaves above that swells slowly on its own; `sub` adds a sine an
// octave below (never under 25 Hz); `wander` (the Drift knob) lets the whole note wander slowly, up to
// about 25 cents. The level is evened out so turning them up does not get much louder.
// `warm` (0-1, 0.10.4 MY-T1; 0 = exactly as before): the upper shimmer partial (two octaves
// up) gives way to a soft octave, the beating partner beats at 0.5 Hz at most whatever the
// note, a quiet detuned low hum sits under it, a slow 10-30 s swell is added, and a soft
// low-pass and a 35 Hz high-pass finish it. Smoothed over 2 s.
// `hum` (0-1, 0.10.5 MY-T2; 0 = as before): a very quiet low undertone (an octave below, folded
// under about 300 Hz, with a soft fifth above it) that breathes on a 10-40 s cycle.
SynthDef(\biome_myc_drone, { |out = 0, gate = 1, freq = 110, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, motion = 0.3, attack = 2.0, release = 4.0,
		shimmer = 0, sub = 0, wander = 0, warm = 0, hum = 0|
	var f, b, partials, sig, env, drift, m, swell, sh, su, dr, glow, w, beat, slow, wbody, hmix, hf, hm, warmed;
	w = Lag.kr(warm.clip(0, 1), 2.0);
	sh = Lag.kr(shimmer.clip(0, 1), 0.5);
	su = Lag.kr(sub.clip(0, 1), 0.5);
	dr = Lag.kr(wander.clip(0, 1), 1.0);       // the Drift knob
	f = VarLag.kr(freq.clip(30, 2000), 1.5) * (2 ** (LFNoise2.kr(0.03 + (dr * 0.12)) * dr * 25 / 1200));
	b = Lag.kr(bright.clip(0, 1), 1.0);
	m = Lag.kr(motion.clip(0, 1), 1.0);
	drift = LFNoise2.kr(Lag.kr(rate.clip(0.05, 8), 1) * (0.2 + (m * 0.8)));
	swell = SinOsc.kr(0.07 + (m * 0.35), Rand(0, 2pi)).range(1 - (m * 0.55), 1);
	partials = [1, 2, 3, 4, 5];
	sig = Mix.fill(partials.size, { |i|
		var n = partials[i];
		SinOsc.ar(f * n * (1 + (drift * (0.002 + (m * 0.01)) * n)), Rand(0, 2pi)) * (b ** i) / n
	});
	beat = 0.003 + (m * 0.009);
	beat = beat + ((beat.min(0.5 / f) - beat) * w);              // warm: never faster than 0.5 Hz
	sig = sig + (SinOsc.ar(f * (1 + beat)) * 0.3);   // beating, wider with motion
	glow = LFNoise2.kr(0.1 + (m * 0.3)).range(0.3, 1);
	sig = sig + ((SinOsc.ar((f * 1.5).clip(20, 16000), Rand(0, 2pi)) * 0.22
		+ (SinOsc.ar((f * 4.006).clip(20, 16000), Rand(0, 2pi)) * 0.1 * (1 - w))
		+ (SinOsc.ar((f * 2).clip(20, 16000), Rand(0, 2pi)) * 0.1 * w)) * sh * glow);
	sig = sig + (SinOsc.ar((f * 0.5).max(25)) * su * 0.55);
	wbody = SinOsc.ar((f * 0.5 * (1 + (LFNoise2.kr(0.05) * 0.0015))).max(25), Rand(0, 2pi)) * 0.12 * w;
	hm = Lag.kr(hum.clip(0, 1), 2.0);
	hf = (f * 0.5).max(30);
	hf = hf * (2 ** ((hf / 300).max(1).log2.ceil.neg));      // folded below about 300 Hz
	hmix = ((SinOsc.ar(hf, Rand(0, 2pi)) * 0.7)
		+ (SinOsc.ar(hf * 1.5 * (1 + (LFNoise2.kr(0.05) * 0.002)), Rand(0, 2pi)) * 0.3))
		* LFNoise2.kr(0.04).range(0.35, 1) * 0.16 * hm;
	slow = SinOsc.kr(1 / Rand(10, 30), Rand(0, 2pi)).range(1 - (w * 0.25), 1);
	sig = (sig + wbody + hmix) * (0.8 + (drift * 0.2)) * swell * slow * 0.5 / (1 + (sh * 0.25) + (su * 0.35) + (w * 0.1));
	warmed = HPF.ar(LPF.ar(LPF.ar(sig, 5000), 5000), 35);
	sig = XFade2.ar(sig, warmed, (w * 2) - 1);
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5), Lag.kr(pan.clip(-1, 1), 1.0)));
})
