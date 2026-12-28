# Fix wrong stock levels after an interrupted import

Support has two stores with unexplained stock differences. In one, a stock
adjustment vanished at a page boundary. In another the nightly process
stopped after an error. Re-running it sometimes imported too much, sometimes
too little. Single-page tests were green before the incident.

Diagnose and fix the importer for normal operation, repeated invocations
and restarts. Existing callers, deployed checkpoints and the warehouse API
must keep working. Read the incident replay and operations contract.
Only edit position.py, posting.py and worker.py in src/stockroom/.
Do not change the service simulators, tests or dependencies.
