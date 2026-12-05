var express = require('express');
var path = require('path');
var crypto = require('crypto');

var config = require('./config');
var store = require('./lib/store');
var orders = require('./lib/orders');
var invoice = require('./lib/invoice');

var productRoutes = require('./routes/products');
var orderRoutes = require('./routes/orders');
var customerRoutes = require('./routes/customers');
var reportRoutes = require('./routes/reports');

var app = express();
app.use(express.json({ limit: '1mb' }));

app.get('/healthz', function (req, res) {
  res.json({ status: 'ok' });
});

if (process.env.NODE_ENV === 'production' && !process.env.APP_PASSWORD) {
  throw new Error('APP_PASSWORD must be set before running in production');
}

app.use(function (req, res, next) {
  var expectedPassword = process.env.APP_PASSWORD;
  if (!expectedPassword) return next();
  var match = /^Basic\s+(.+)$/i.exec(req.headers.authorization || '');
  if (match) {
    var pair = Buffer.from(match[1], 'base64').toString('utf8');
    var colon = pair.indexOf(':');
    var username = colon < 0 ? '' : pair.slice(0, colon);
    var password = colon < 0 ? '' : pair.slice(colon + 1);
    var expectedUsername = process.env.APP_USERNAME || 'operator';
    var userBuf = Buffer.from(username);
    var expectedUserBuf = Buffer.from(expectedUsername);
    var passBuf = Buffer.from(password);
    var expectedPassBuf = Buffer.from(expectedPassword);
    if (userBuf.length === expectedUserBuf.length && passBuf.length === expectedPassBuf.length &&
        crypto.timingSafeEqual(userBuf, expectedUserBuf) && crypto.timingSafeEqual(passBuf, expectedPassBuf)) {
      return next();
    }
  }
  res.set('WWW-Authenticate', 'Basic realm="ShopLedger", charset="UTF-8"');
  res.status(401).send('Authentication required');
});

app.use(express.static(path.join(__dirname, 'public')));

app.use('/api', productRoutes);
app.use('/api', orderRoutes);
app.use('/api', customerRoutes);
app.use('/api', reportRoutes);

// Added Nov 2021 (Neha): Printable HTML invoice view for the accountant
app.get('/orders/:id/invoice', function (req, res) {
  var db = store.read();
  var o = orders.get(db, req.params.id);
  if (!o) return res.status(404).send('Order not found');
  res.send(invoice.render(o));
});

// app.get('/api/orders/:id/pdf', function (req, res) { ... });  // never finished

if (require.main === module) {
  app.listen(config.port, function () {
    console.log('ShopLedger listening on http://localhost:' + config.port);
  });
}

module.exports = app;
