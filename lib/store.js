var fs = require('fs');
var path = require('path');

var DB_FILE = process.env.SHOPLEDGER_DB_FILE || path.join(__dirname, '..', 'data', 'db.json');
var SEED_FILE = path.join(__dirname, '..', 'data', 'db.json');

function ensureStructure(db) {
  if (!db.products) db.products = [];
  if (!db.orders) db.orders = [];
  if (!db.customers) db.customers = [];
  if (!db.settlements) db.settlements = [];
  if (!db.auditLog) db.auditLog = [];
  if (!db.nextOrderId) db.nextOrderId = 1001;
  if (!db.nextSettlementId) db.nextSettlementId = 501;
  return db;
}

exports.read = function () {
  if (!fs.existsSync(DB_FILE)) {
    fs.mkdirSync(path.dirname(DB_FILE), { recursive: true });
    if (DB_FILE !== SEED_FILE) {
      var seed = JSON.parse(fs.readFileSync(SEED_FILE, 'utf8'));
      fs.writeFileSync(DB_FILE, JSON.stringify({
        products: seed.products || [], orders: [], customers: [], settlements: [], auditLog: [],
        nextOrderId: 1001, nextSettlementId: 501
      }, null, 2));
    }
  }
  var raw = fs.readFileSync(DB_FILE, 'utf8');
  var parsed = JSON.parse(raw);
  return ensureStructure(parsed);
};

exports.write = function (db) {
  ensureStructure(db);
  fs.mkdirSync(path.dirname(DB_FILE), { recursive: true });
  var tempFile = DB_FILE + '.' + process.pid + '.tmp';
  fs.writeFileSync(tempFile, JSON.stringify(db, null, 2));
  fs.renameSync(tempFile, DB_FILE);
};

exports.appendAudit = function (db, action, details) {
  if (!db.auditLog) db.auditLog = [];
  db.auditLog.unshift({
    ts: new Date().toISOString(),
    action: action,
    details: details || ''
  });
  if (db.auditLog.length > 100) {
    db.auditLog = db.auditLog.slice(0, 100);
  }
};
