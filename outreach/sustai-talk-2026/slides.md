---
marp: true
theme: default
header: ''
headingDivider: 1
footer: 'James Carlyle Neuromorphic Research Update October 2026'
style: |
  section {
    background-image: 
      url('../images/sustai-logo.png'),
      url('../images/uos-logo.png'),
      url('../images/ukri-logo.png');
    background-position: 
      20px 20px, 
      220px 20px, 
      420px 20px;
    background-size: 
      auto 30px, 
      auto 30px, 
      auto 30px;
    background-repeat: no-repeat;
    font-size: 1.3em;
    padding-top: 80px !important;
    padding-left: 60px;
    padding-right: 60px;
    padding-bottom: 60px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
  }

  section footer {
    font-size: 0.6em;
    color: #777;
  }

  section {
    --image-gap: 10px;
    --right-width: 44%;
    --right-top: 100px;

    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    padding: 50px;
  }

  section > h1,
  section > h2 {
    margin: 0 0 12px;
  }

  section > p,
  section > ul,
  section > ol {
    margin-top: 0;
    margin-bottom: 12px;
  }

  /* Images below the text, in one horizontal row. */
  section.images-below > p:has(> img[alt~="row"]) {
    display: flex;
    flex-direction: row;
    justify-content: center;
    align-items: flex-start;
    gap: var(--image-gap);
    margin: 12px 0 0;
    padding: 0;
    line-height: 0;
  }

  /* Reserve space for the right-hand image column. */
  section.images-right {
    padding-right: calc(var(--right-width) + 80px);
  }

  /* Right-hand images, stacked closely together. */
  section.images-right > p:has(> img[alt~="stack"]) {
    position: absolute;
    top: var(--right-top);
    right: 50px;
    width: var(--right-width);

    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--image-gap);
    margin: 0;
    padding: 0;
    line-height: 0;
  }

  /* Keep individual Marp image sizes effective. */
  section.images-below img[alt~="row"],
  section.images-right img[alt~="stack"] {
    display: block;
    flex: 0 0 auto;
    max-width: 100%;
    object-fit: contain;
    margin: 0;
  }

  /* Ignore hard line breaks inside image groups. */
  section.images-below > p:has(> img[alt~="row"]) > br,
  section.images-right > p:has(> img[alt~="stack"]) > br {
    display: none;
  }



---

# Research: Hardware-aware in-situ learning in an analog spiking neural network.

James Carlyle, AI for Sustainability CDT, Sustainable Electronic Technologies, University of Southampton.

Supervised by Dr. Firman Simanjuntak and Prof. Mark Zwolinski, University of Southampton.

# Topics

- My goal

- What is a spiking neural network?

- What is a spiking neuron?

- What is a memristor?

- What neuromorphic roles can a memristor play?

- Let's talk about variability.

- What is in-situ learning?

- How does variabililty affect the ability to learn?



# Motivation
<!-- _class: images-below -->

- In traditional digital "Von-Neumann" architecture, data transfer between CPU and memory consumes 10-100x more energy than the logic operation [3]. In-memory computing (IMC) minimises data movement to improve efficiency.
- The human brain is an amazingly energy-efficient Spiking Neural Network. [Meaningless statistics: It contains ~86 billion neurons, ~100 trillion synapses, averaging ~4Hz with just 20 watts of power [1, 2]]. 
- Analog nano-scale devices can use pico or femto Joules of energy, but analog devices are subject to intrinsic variability.

My research goal is to:

- **characterise** existing memristors,
- **simulate** a multi-layer spiking neural network using collected data,
- **build** it using newly-fabricated memristor devices,
- then **train** it using on-chip learning methods, 
- and understand whether **variability** enables or hinders performance.

<!-- _footer: "1. https://www.nist.gov/blogs/taking-measure/brain-inspired-computing-can-help-us-create-faster-more-energy-efficient  2. https://www.fhi.ox.ac.uk/brain-emulation-roadmap-report.pdf updated at https://arxiv.org/pdf/2510.15745 3. https://arxiv.org/abs/2401.14428" -->

# What is a spiking neural network?
<!-- _class: images-below -->

- Similar to artificial neural network:
  - **Synapses** have weights, **neurons** have non-linear activation functions. 
  - The spiking network has receptive fields which are inherently spatial/temporal.
  - Fields determined by spatial extent of synaptic weights, membrane time-constants, lateral inhibition, and network depth.
  - Varying time-constant neurons can capture multiple temporal scales.
- Information is encoded by spike frequency or timing, not by amplitude.

![row h:300](./images/ribeiro-spiking-network.png)

<!-- _footer: "1. https://www.sciencedirect.com/science/article/pii/S0167865524002344" -->

# What is a spiking neuron?
<!-- _class: images-below -->

The spiking behaviour of a neuron is a **non-linear activation function**, equivalent to sigmoid or ReLU in ANN.

![row w:1200](./images/spiking-neuron-animation.gif)

<!-- _footer: "1. https://medium.com/thedeephub/understand-spiking-neural-network-through-code-implementation-8b48fc7f096b" -->

# Biological neurons exhibit 6 main behaviours:
<!-- _class: images-right -->

1. Integration.
2. Threshold firing.
3. Cascading spikes.
4. Homeostastis (firing reduces sensitivity).
5. Refactory period.
6. Stochasticity.

Some of these behaviours may only be a consequence of biological chemistry and not relevant to training and inference. 

![stack w:600](./images/zhao-spiking.png)

<!-- _footer: "1. https://www.nature.com/articles/s41928-025-01488-x" -->

# Spiking neural network visualisation

<div style="width: 100%; height: 100vh; overflow: hidden; position: relative;">
  <iframe 
    src="simple-binary-2-synapse-snn-sim.html" 
    style="position: absolute; border: none; width: 1100px; height: 700px; transform: scale(0.95); transform-origin: top left;">
  </iframe>
</div>


# How can spiking neurons be implemented in electronics?
<!-- _class: images-right -->

(Two simple examples; there are entire fields of research as well as specialised chips, such as Intel Loihi, IBM TrueNorth, UoM SpiNNAker, BrainChip Akida).
- In the digital domain, with transistors and binary spikes.
  - This breadboard example uses Adder, Comparator, and Flip-flop register devices, and contains about 500 transistors.
- In the analog domain, with a charge storage and threshold device.
  - A capacitor and MOSFET transistors to form a CMOS LIF neuron.
  - A single MOSFET with floating body.
  - A volatile threshold memristor and capacitor. This SpiceLT uses an idealised VO2 memristor.

![stack h:180](./images/logicbench-digital-neuron.png)
![stack h:180](../../simulation/ltspice/lif-vo2/idealised-vo2-neuron-spicelt.png)
![stack h:180](../../simulation/ltspice/lif-vo2/idealised-vo2-neuron.png)

# What is a memristor?
<!-- _class: images-right -->

Leon Chua predicted the memristor, the missing 4th fundamental passive device, in 1971. 

- Flux is the integral of voltage
- Charge is the integral of current.
- A Resistance relates voltage and current.
- An Inductance relates flux and current.
- A Capacitance relates charge and voltage.
- A **Memristance** relates flux and charge.

Researchers at HP Labs built the first working memristor in 2008.

![stack w:400](./images/chua-4th-device.png)

<!-- _footer: "1. https://www.nature.com/articles/s41928-018-0074-4" -->

# What types of memristor exist? 
<!-- _class: images-right -->
There are 4 types of memristor (even the taxonomy is debated):

- (a) **Resistive switching**, notably **metal-cation** and oxygen-vacancy nano-scale **filaments**. e.g. SnO, ZnO (Ag filament), TiOx (oxygen vacancy), 
- (b) Phase change, e.g. VO2 (reversible metal–insulator transition by Joule heating, up to 5 orders of magnitude conductivity change).
- (c) Spintronics.
- (d) Ferroelectric, e.g. AntiFerroElectricFET, which can store volatile electrostatic polarisation energy in displaced dipoles.

![stack w:500](./images/in-hyuk-im-4-types.png)

<!-- _footer: "1. https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/aisy.202000105" -->

# How do filaments integrate voltage and current?
<!-- _class: images-below -->

- Memristance behaves like a resistance which depends on the history of charge that has flowed through the device.
- Typical memristor: Ag electrode | ZnO insulator layer | Pt electrode.  
- Applying a voltage across electrodes, the Ag (silver) is oxidised to form Ag+ ions + electrons.
- Ag+ ions migrate through ZnO defects, reduced at the anode to Ag, and form a cluster which begins to bridge the electrodes.
- A complete bridge moves the memristor from high resistive state (HRS) to low resistive state (LRS).
- Below a holding voltage, the filament ruptures due to high surface energy to form spheres (Ostwald ripening - ice cream).

![row h:250](./images/minika-ozga-filamentary-resistive.png)

<!-- _footer: "1. https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/aisy.202000105" -->

# What roles can memristors play in neuromorphic computing?
<!-- _class: images-right -->

- As a **synapse**, with a programmable weight. 
- This requires **non-volatile** behaviour.
- A memristor array can create a summable current based on known applied voltages at known conductances.

![stack w:500](./images/dias-memristors-a-journey.png)

<!-- _footer: "1. https://www.nature.com/articles/s41928-018-0074-4" -->

# What roles can memristors play in neuromorphic computing?
<!-- _class: images-right -->

- As a **neuron**, with a highly non-linear voltage-dependent conductance. 
- A sudden increase in conductance generates an output spike.
- This requires repeatable, consistent **volatile** behaviour.

![stack w:500](./images/deepthi-adaptive-memristor.png)
![stack w:500](./images/xia-memristive-crossbar.png)

<!-- _footer: "1. https://www.nature.com/articles/s41928-018-0074-4" -->

# Variability in memristors as synapses
<!-- _class: images-below -->

- Memristors exhibit Cycle-to-Cycle (C2C) and Device-to-Device (D2D) variability.
- Variability is an advantage as a source of entropy in random number generation. 
- During training, C2C and D2D variability can be tolerated by using more or fewer potentiation pulses to reach the desired weight, but it implies device-specific training.
- During inference, stable read-to-read conductance is needed.

![row h:300](./images/aidan-taox-c2c.png)

<!-- _footer: "1. Aidan Graham, TaOx memristor potentiation and depression response, 2026." -->

# ZnO memristors as neurons
<!-- _class: images-right -->
(The curse of C2C variability)

- First device characterisation results of 2022 ZnO/Ag fabricated wafers were promising.
- Further tests demonstrated a high-resistance-state (HRS) to low-resistance-state (LRS) transition voltage between 1V and 3.5V.
- For neurons, low C2C variability and consistent threshold firing is likely to be beneficial.

![stack h:100](./images/D131-SA10-D29-IV-sweep-5V-10uA.png)
![stack w:600](./images/D131-SA10-D29-3pulse-4V-2uS.png)
![stack h:140](./images/D133-SA10-D29-IV-4V-10uA.png)
![stack w:600](./images/D131-SA10-H25-24-pulse-1_2V-20uS-3-runs.png)

<!-- _footer: "1. ZnO/Ag, I/V sweep 5V 10uA compliance. 2. ZnO/Ag, 3 pulse 4V 5uS. 3. ZnO/Ag, I/V sweep 5V 5uA compliance. 4. ZnO/Ag, 20 pulse 1.2V 10uS." -->

# TiOx memristors as neurons
<!-- _class: images-below -->

- In order to build a breadboard neuron, a packaged volatile memristor was needed.
- Pt/TiOx/Au packaged memristors were available and characterised using a FPGA measurement board.
- Operating a regime which preserves volatile behaviour is hard - although a compliance current was set, most of the devices were damaged during testing with a permanent filament and low resistance state.
- Although the I/V sweep shows clear hysterisis, the conductance after the voltage has fallen is non-zero.
- The neuron would remain in a refractory state; post-spike charge would continue to drain through the memristor.

![row h:200](../../measurements/alex-wang-tiox/W23B10-iv-1V.png)
![row h:200](../../measurements/alex-wang-tiox/arcone-tiox-volatile-read.png)
![row h:200](../../simulation/ltspice/lif-tiox/tiox-actual-neuron.png)

<!-- _footer: "1. TiOx/Pt, I/V sweep 1V. 2. TiOx, 1 pulse 2V 100us, 200 read 0.3V. 3. LTSpice simulation of capacitor/memristor neuron." -->

# SnO memristors as neurons
<!-- _class: images-below -->

- A further set of packaged Ag/SnO/TiN memristors was characterised.
- A 2V pulse of 100us was applied, followed by 200 0.3v reads.
- Following 10s relaxation, relaxation to a high (10x) resistance state was seen.

![stack h:200](../../measurements/new/W1B1-2V-1s-pulse-0_3V-1s-read-30s-interval.png)
![stack h:200](../../measurements/new/W5B5-2-5V-1s-pulse-0_3V-1s-read-30s-interval.png)

<!-- _footer: "1. SnO/Ag, 1 pulse 2V 100us, 200 read 0.3V, 30s rest. 2. SnO/Ag, 1 pulse 2-5V 100us, 200 read 0.3V, 30s rest." -->

# Variability in biological neurons
<!-- _class: images-right -->

- Significant variability also exists in biological neurons.
- Eight superimposed recordings of the potential in a node of Ranvier in a frog's sciatic nerve.
- The figure shows variable spike timing, and failure to generate a spike, under repeated stimulation.
- Despite variability, biological neurons are capable of learning.

![stack w:600](./images/white-channel-noise-frog.png)

<!-- _footer: "1. Channel noise in neurons, White, J et al DOI: 10.1016/S0166-2236(99)01521-0." -->

# What is in-situ (on-chip) learning?
<!-- _class: images-right -->

- Spiking Neural Networks cannot use standard back-propagation, as the spikes cannot be differentiated. 
- Surrogate gradient descent is one work-around, normally used off-chip. 
- Spike Timing-Dependent Plasticity (STDP) depends on the relative timing of spikes of pre-synaptic and post-synaptic neurons. 
- An example of Hebbian learning: "Neurons which fire together wire together."

On-chip learning may require complex peripheral circuitry. 

![stack w:600](./images/prezioso-stdp.png)

<!-- _footer: "1. https://www.nature.com/articles/s41467-018-07757-y" -->

# What is in-situ (on-chip) learning?
<!-- _class: images-right -->

- A variant, Voltage Dependent Synaptic Plasticity (VDSP) relies on voltage difference between the "pre-synaptic neuron" and the "post-synaptic" neuron at its firing point.
- VDSP relies on a negative reset voltage and an observable decay to a resting voltage.
- Weight update is proportional to the voltage difference.

Compact and low-energy circuit design for on-chip learning is expected to be a critical success factor. ​

![stack w:600](./images/garg-vdsp.png)

<!-- _footer: "1. https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2022.983950/full" -->

# STDP visualisation
<div style="width: 100%; height: 100vh; overflow: hidden; position: relative;">
  <iframe 
    src="https://tpavlic.github.io/asu-bioinspired-ai-and-optimization/memristors/memristor_stdp_array.html#f" 
    style="position: absolute; top: -700px; left: -000px; width: 1000px; height: 1450px; border: none; transform: scale(1.1); transform-origin: top left; overflow: hidden;">
  </iframe>
</div>

<!-- _footer: "1. Brilliant simulations at https://tpavlic.github.io/asu-bioinspired-ai-and-optimization/memristors/memristor_stdp_array.html" -->

# STDP learning simulation
<!-- _class: images-right -->

- Python/C++ Brian2 spiking neural network package is chosen simulate the effect of controlled variability in neuron parameters and the effectiveness of STDP as a learning approach.
- Baseline model follows the 2015 paper of Diehl & Cook, "Unsupervised learning of digit recognition using STDP" with Poisson rate-encoding of image pixel intensity, 2*400 neurons.
- Initial results demonstrate a classification precision of 88% and recall of 88% achieved after training on 60,000 MNIST samples, matching the literature. Being used to provide a baseline for my variability research.

![stack w:600](./images/diehl-brian2-60K-no-modification.png) 

<!-- _footer: "1. https://brian2.readthedocs.io/en/stable/examples/frompapers.Diehl_Cook_2015.html"-->

# What effect might memristor variability have on learning?
<!-- _class: images-right -->

- Using the same Brian2/Diehl model, spiking threshold voltage variability is introduced to see the impact on feature detection.
- First variability tested is spike-to-spike threshold variability, with S.D. of 5mV added to each spike cycle for all nodes during training and testing.
- Precision falls to 16% and recall falls to 13%.  

![stack w:600](./images/diehl-brian2-threshold-variability-5mV-SD.png) 

<!-- _footer: "1. Same model, but spike-to-spike 5mV threshold standard deviation applied."-->

# Can a larger network ameliorate the impact of variability?
<!-- _class: images-bottom -->

![row w:1000 h:525](./../../simulation/brian2-diehl/logs/261110-threshold-variance-0-5mV/confusion-matrix-grid.png) 

# Conclusions

- Physical memristor characterisation results show significant variability in cycle-to-cycle spike formation and rupture. 
- Simulated STDP learning of the MNIST dataset demonstrates that threshold firing variability has an impact on the ability of a spiking neural network to learn effectively. 
- C2C threshold variability in memristor neurons may limit the ability to train through on-chip learning. 
- Need to understand whether variability matters for both training AND inference.
- Need to understand how biological networks manage to learn despite variability.
- Still looking for a memristor material which resets to a very high resistance at low voltage.

James Carlyle
james.carlyle@soton.ac.uk
