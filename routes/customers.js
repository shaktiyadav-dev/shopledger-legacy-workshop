var express = require('express');
var store = require('../lib/store');
var ledger = require('../lib/ledger');

var router = express.Router();

router.get('/customers', function (req, res) {
  var db = store.read();
  res.json({
    customers: ledger.listCustomers(db),
    settlements: (db.settlements || []).slice(0, 25)
  });
});

router.post('/customers/:id/settle', function (req, res) {
  var db = store.read();
  var body = req.body || {};
  var requestId = String(body.requestId || '').trim();
  if (requestId) {
    var prior = (db.settlements || []).filter(function (s) { return s.requestId === requestId; })[0];
    if (prior) {
      if (prior.customerId != req.params.id) {
        return res.status(409).json({ error: 'Request ID was already used for a different customer' });
      }
      var current = ledger.findCustomer(db, req.params.id);
      if (!current) return res.status(404).json({ error: 'Customer not found' });
      return res.status(200).json({ ok: true, settlement: prior, customer: current });
    }
  }

  // Pass amount directly from request payload
  var result = ledger.recordSettlement(
    db,
    req.params.id,
    body.amount,
    body.mode || 'upi',
    body.note || ''
  );

  if (!result.ok) {
    return res.status(400).json({ error: result.error });
  }

  result.settlement.requestId = requestId;

  store.appendAudit(
    db,
    'KHATA_SETTLEMENT',
    result.customer.name + ' settled ₹' + body.amount + ' via ' + (body.mode || 'upi').toUpperCase()
  );
  store.write(db);

  res.status(201).json(result);
});

module.exports = router;
