# Two checks finish inside their time limit on a busy machine

The multiplex drift detector check and the prior-art check can run past their time limit when the machine is busy, and
a timeout there refuses a fold-in or a push that changed nothing near them. This makes both finish in time.
