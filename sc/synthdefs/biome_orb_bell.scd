// ORBITAL note, family 1: Bell (Stage 4, OR-B). A struck bell: four inharmonic sine
// partials (ratios 1, 2.76, 5.40, 8.93), the higher ones quieter and shorter.
// One-shot: frees itself when the longest partial has died away.
//   freq: Hz; amp: 0-0.25 (bounded); pan: -1 to 1; bright: 0-1 (louder upper partials,
//   a sharper strike); decay: seconds (0.05-8) of the lowest partial.
// UGens: SinOsc, EnvGen, Env.perc, LeakDC, Pan2 (SuperCollider help).
SynthDef(\biome_orb_bell, { |out = 0, freq = 440, amp = 0.05, pan = 0, bright = 0.5, decay = 3|
	var f, b, d, ratios, amps, sig;
	f = freq.clip(30, 4000);
	b = bright.clip(0, 1);
	d = decay.clip(0.05, 8);
	ratios = [1, 2.76, 5.40, 8.93];
	amps = [1, 0.5, 0.25, 0.12] * [1, 1, b * 1.5 + 0.2, b * 1.5 + 0.1];
	sig = Mix.fill(4, { |i|
		SinOsc.ar((f * ratios[i]).min(16000)) * amps[i] *
			EnvGen.kr(Env.perc(0.002, d / (ratios[i] ** 0.5), 1, -4),
				doneAction: if(i == 0, Done.freeSelf, Done.none))
	}) * 0.45;
	Out.ar(out, Pan2.ar(LeakDC.ar(sig) * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
