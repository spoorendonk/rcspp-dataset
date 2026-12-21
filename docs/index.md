# rcspp-dataset

% The README from its docs:start marker, with the site's own figure in place
% of the README's <picture>, whose relative paths do not resolve here.

```{include} ../README.md
:relative-docs: docs/
:start-after: <!-- docs:start -->
:end-before: <!-- figure:start -->
```

% Drawn by figures/make_figure.py from the instance and its .sol file; one copy
% per colour mode.

```{figure} figures/optimal-path-light.svg
:figclass: only-light
:align: center
:width: 480px
:alt: The customers of E-n76-k14_a as circles, and its optimal path as a loop from the depot through eight of them.

E-n76-k14_a of the roberti set: a larger circle is a customer with a larger
profit, and the loop is the optimal elementary path, of cost −3.788.
```

```{figure} figures/optimal-path-dark.svg
:figclass: only-dark
:align: center
:width: 480px
:alt: The customers of E-n76-k14_a as circles, and its optimal path as a loop from the depot through eight of them.

E-n76-k14_a of the roberti set: a larger circle is a customer with a larger
profit, and the loop is the optimal elementary path, of cost −3.788.
```

```{include} ../README.md
:relative-docs: docs/
:start-after: <!-- figure:end -->
```

```{toctree}
:hidden:

sets
optima
paths
tables
```
