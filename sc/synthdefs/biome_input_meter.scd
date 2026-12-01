// BIOME input meter: reports the peak level of the first two hardware inputs.
// It only measures; it does not pass input to the outputs (no monitoring, no feedback).
SynthDef(\biome_input_meter, { |meter_rate = 20|
	var level = PeakFollower.ar(SoundIn.ar([0, 1]), 0.999);
	SendReply.kr(Impulse.kr(meter_rate), '/biome/input', A2K.kr(level));
})
