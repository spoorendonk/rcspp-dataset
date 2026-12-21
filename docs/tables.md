# Tables

% docs/conf.py appends the rest of this page at every build, from the sets'
% optimal*.csv files and solutions/ folders: a summary, then a table per set.

Every reference value of the dataset and whether a stored path reaches it, generated from the files of this version at the time the site was built: `optimal.csv` gives the elementary column and `optimal-ng<k>.csv` the ng <k> one (see [Reference optima](optima.md) for what a value means and how it was proven, and [Optimal paths](paths.md) for the `.sol` files).

In a table, **—** is an instance with no value at that level, as its table has no row for it. A value is the cost of the cheapest path that visits at least one customer, whatever its sign; 0.000 is such a cost too. In the *path* column, *yes* is a `.sol` file beside the value, and ***no*** a value with no path yet.
