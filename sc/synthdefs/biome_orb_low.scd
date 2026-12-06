// ORBITAL note, family 4: Low (Stage 4, OR-B). A low, wooden, marimba-like tone: a
// sine with its fourth partial (marimba bars are tuned near 1:4), a quick soft mallet
// click and a low-pass filter. One-shot: frees itself when it has died away.
//   freq: Hz; amp: 0-0.25 (bounded); pan: -1 to 1; bright: 0-1 (more of the upper
//   partial and click); decay: seconds (0.05-8).
// UGens: SinOsc, LPF, EnvGen, Env.perc, LeakDC, Pan2 (SuperCollider help).
SynthDef(\biome_orb_low, { |out = 0, freq = 110, amp = 0.05, pan = 0, bright = 0.5, decay = 1.5|
	var f, b, d, fund, upper, click, sig;
	f = freq.clip(30, 4000);
	b = bright.clip(0, 1);
	d = decay.clip(0.05, 8);
	fund = SinOsc.ar(f) * EnvGen.kr(Env.perc(0.004, d, 1, -4), doneAction: Done.freeSelf);
	upper = SinOsc.ar((f * 3.98).min(16000)) * EnvGen.kr(Env.perc(0.002, d * 0.25, 1, -6)) * (0.15 + (b * 0.35));
	click = LPF.ar(SinOsc.ar((f * 9).min(12000)), 3000) * EnvGen.kr(Env.perc(0.0005, 0.015)) * b * 0.2;
	sig = LPF.ar(LeakDC.ar(fund + upper + click), (f * b.linexp(0, 1, 6, 20)).clip(200, 16000));
	Out.ar(out, Pan2.ar(sig * 0.8 * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
