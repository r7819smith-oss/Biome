// A test tone written to a bus (default: nothing). The integration tests start it at the tail
// of the output group, where BIOME's input stage runs, to stand in for the line in on a
// machine with no audio input (found with PRISM, 0.9.0a2: a synth earlier in the order
// reads silence from a bus written later unless it reads with InFeedback).
SynthDef(\biome_test_tone_in, { |out = 0, freq = 440, amp = 0.2|
	Out.ar(out, SinOsc.ar(freq, 0, amp.clip(0, 0.3)) ! 2);
})
