# Separation process explorer

By Angel Mora

An interactive page for exploring distillation, absorption, steam stripping, liquid-liquid extraction and flash separation. Pick a unit and a condition to see how purity, energy use and cost change, in 2D and 3D.

- Process results come from Aspen Plus V15 simulations.
- Equipment sizes and costs are estimates from published correlations, for comparing designs. They are not quotes.
- Methods, price sources and limits are listed at the bottom of each technique's page.
- Built with AI-assisted development in plain HTML, CSS and JavaScript, with three.js for the 3D views.

The Python scripts and Aspen input files that produced the data are in [`code/`](code), with a guide to how they fit together.

To run it locally, serve this folder with any static web server, for example `python3 -m http.server`.
