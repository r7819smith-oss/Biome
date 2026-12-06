// BIOME shared effects (Stage 2, milestone 2E; DESIGN_SPEC.md §5.4): a stereo delay and
// a stereo reverb on the instrument mix, before the safety master. Reads the private
// mix bus and replaces it with dry + delay + reverb, so everything still passes the
// master's limiter and ceiling. Sends are set per instrument (0 = no effect).
// Safety: delay feedback is limited to 0.85, the feedback path is low-passed, DC-blocked
// and soft-saturated (tanh), so it can never run away; all controls are smoothed.
// Dry monitoring of the audio inputs is added after this synth, so it stays dry.
// 0.6.0a4 (Roy): `glide` is how long a change takes: 0.3 s for knobs, the Swap fade
// (8 s to start) when the front and background instruments change places, so the
// effects move from one instrument's settings to the other's without a jump.
SynthDef(\biome_fx, { |bus = 0, reverb = 0, delay = 0, size = 0.75, time = 0.45,
		feedback = 0.4, glide = 0.3|
	var dry, rv, dl, dt, fb, back, din, d, rin, r, g;
	dry = In.ar(bus, 2);
	g = glide.clip(0.05, 30);
	rv = VarLag.kr(reverb.clip(0, 1), g, warp: \sin);
	dl = VarLag.kr(delay.clip(0, 1), g, warp: \sin);
	dt = Lag.kr(time.clip(0.05, 2.0), max(g, 1.0));    // glides, so a change bends, not clicks
	fb = VarLag.kr(feedback.clip(0, 0.85), g, warp: \sin);
	back = LocalIn.ar(2);
	din = (dry * dl) + (back * fb);
	d = DelayC.ar(din, 2.0, [dt, dt * 1.5]);           // left and right at different times
	d = LeakDC.ar(LPF.ar(d, 6000)).tanh;
	LocalOut.ar(d.reverse);                            // each echo crosses to the other side
	rin = (dry * rv) + (d * rv * 0.5);
	r = FreeVerb2.ar(rin[0], rin[1], 1, Lag.kr(size.clip(0, 1), max(g, 0.5)), 0.5);
	ReplaceOut.ar(bus, dry + d + (r * 1.5));
})
