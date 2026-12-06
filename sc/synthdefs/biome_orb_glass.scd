// ORBITAL note, family 3: Glass (Stage 4, OR-B). A glassy ping: a sine with its
// slightly stretched octave and twelfth, plus a tiny bright tick of filtered noise.
// One-shot: frees itself when the ping has died away.
//   freq: Hz; amp: 0-0.25 (bounded); pan: -1 to 1; bright: 0-1 (more tick and upper
//   partials); decay: seconds (0.05-8).
// UGens: SinOsc, WhiteNoise, HPF, EnvGen, Env.perc, LeakDC, Pan2 (SuperCollider help).
SynthDef(\biome_orb_glass, { |out = 0, freq = 880, amp = 0.05, pan = 0, bright = 0.5, decay = 2|
	var f, b, d, body, tick, sig;
	f = freq.clip(30, 4000);
	b = bright.clip(0, 1);
	d = decay.clip(0.05, 8);
	body = (SinOsc.ar(f) + (SinOsc.ar((f * 2.01).min(16000)) * (0.25 + (b * 0.3)))
		+ (SinOsc.ar((f * 3.03).min(16000)) * b * 0.2))
		* EnvGen.kr(Env.perc(0.001, d, 1, -5), doneAction: Done.freeSelf);
	tick = HPF.ar(WhiteNoise.ar, 4000) * EnvGen.kr(Env.perc(0.0005, 0.02)) * b * 0.3;
	sig = LeakDC.ar(body * 0.5 + tick);
	Out.ar(out, Pan2.ar(sig * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
