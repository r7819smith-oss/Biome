// BIOME instrument lane (BG-A, AD-49): each running instrument writes to its own stereo
// lane bus; this synth brings the lane into the mix bus at the lane's level. The
// instrument in front plays at 1; one kept playing in the background (the "bed") at the
// Bed level (up to +6 dB, 0.8.0a10: Roy wanted the background able to match or beat the front). Smoothed, so a change of level or role never clicks. Runs at the head of
// the output group, before the shared effects, so both instruments reach the effects,
// the recorder (mix) and the master safety stage.
// 0.6.0a4 (Roy): `lag` is how long a change of level takes: 0.5 s for the Background
// level control, the Swap fade (8 s to start) when the two instruments change places.
SynthDef(\biome_lane, { |in_bus = 0, out = 0, amp = 1, lag = 0.5|
	var sig = In.ar(in_bus, 2);
	sig = Sanitize.ar(sig);
	Out.ar(out, sig * VarLag.kr(amp.clip(0, 2), lag.clip(0.05, 30), warp: \sin));
})
