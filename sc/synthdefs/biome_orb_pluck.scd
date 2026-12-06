// ORBITAL note, family 2: Pluck (Stage 4, OR-B). A plucked string (Karplus-Strong,
// the Pluck UGen) excited by a short noise burst, through a low-pass filter.
// One-shot: frees itself after `decay` plus a short tail.
//   freq: Hz; amp: 0-0.25 (bounded); pan: -1 to 1; bright: 0-1 (a brighter pluck);
//   decay: seconds (0.05-8) for the string to ring down.
// UGens: Pluck, WhiteNoise, Impulse, LPF, Line, LeakDC, Pan2 (SuperCollider help).
SynthDef(\biome_orb_pluck, { |out = 0, freq = 220, amp = 0.05, pan = 0, bright = 0.5, decay = 2|
	var f, b, d, sig;
	f = freq.clip(30, 4000);
	b = bright.clip(0, 1);
	d = decay.clip(0.05, 8);
	sig = Pluck.ar(LPF.ar(WhiteNoise.ar, b.linexp(0, 1, 1500, 12000)), Impulse.kr(0),
		1 / 30, 1 / f, d, b.linlin(0, 1, 0.45, 0.12));
	sig = LPF.ar(LeakDC.ar(sig), (f * b.linexp(0, 1, 4, 16)).clip(200, 16000)) * 1.2;
	sig = sig * Line.kr(1, 1, d + 0.3, doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
