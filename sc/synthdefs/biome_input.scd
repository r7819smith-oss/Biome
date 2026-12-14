// BIOME input stage (Stage 1, milestone 1D). Replaces biome_input_meter.
// Chain for hardware inputs 1-2: NaN/inf removal -> DC blocking -> smoothed input gain,
// then
//   (a) the input bus, where instruments that listen will read it (from Stage 3);
//   (b) the input meter reported to BIOME (after the gain, so it shows what BIOME gets);
//   (c) dry monitoring into the mix bus, off by default, smoothed, and through the
//       master safety chain like every other sound (limiter, ceiling).
// gain is an amplitude (0 to 16, i.e. up to +24 dB); dry is an amplitude (0 to 1).
SynthDef(\biome_input, { |gain = 1, dry = 0, input_bus = 0, mix_bus = 0, meter_rate = 20, mode = 4|
	var sig, level, amps, only0, only1, auto;
	sig = SoundIn.ar([0, 1]);
	// 0.10.0 (Roy: an interface with one source plugged in sounded mono): 0 inputs 1+2 as left and right,
	// 1 input 1 on both sides, 2 input 2 on both sides, 3 both inputs mixed on both sides
	// 4 automatic: if only one input has a signal it plays on both sides, else stereo
	amps = Amplitude.kr(sig, 0.05, 1.0);
	only0 = Lag.kr(amps[0] > ((amps[1] * 20) + 0.001), 0.3);
	only1 = Lag.kr(amps[1] > ((amps[0] * 20) + 0.001), 0.3);
	auto = (sig * (1 - only0 - only1)) + ((sig[0] ! 2) * only0) + ((sig[1] ! 2) * only1);
	sig = Select.ar(mode.round.clip(0, 4), [sig, sig[0] ! 2, sig[1] ! 2, ((sig[0] + sig[1]) * 0.5) ! 2, auto]);
	sig = Sanitize.ar(sig);
	sig = LeakDC.ar(sig);
	sig = sig * Lag.kr(gain.clip(0, 16), 0.1);
	level = PeakFollower.ar(sig, 0.999);
	SendReply.kr(Impulse.kr(meter_rate), '/biome/input', A2K.kr(level));
	Out.ar(input_bus, sig);
	Out.ar(mix_bus, sig * Lag.kr(dry.clip(0, 1), 0.1));
})
