// BIOME instrument lane (BG-A, AD-49): each running instrument writes to its own stereo
// lane bus; this synth brings the lane into the mix bus at the lane's level. The
// instrument in front plays at 1; one kept playing in the background (the "bed") at the
// Bed level. Smoothed, so a change of level or role never clicks. Runs at the head of
// the output group, before the shared effects, so both instruments reach the effects,
// the recorder (mix) and the master safety stage.
SynthDef(\biome_lane, { |in_bus = 0, out = 0, amp = 1|
	var sig = In.ar(in_bus, 2);
	sig = Sanitize.ar(sig);
	Out.ar(out, sig * Lag.kr(amp.clip(0, 1), 0.5));
})
