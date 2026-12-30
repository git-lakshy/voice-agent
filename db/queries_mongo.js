// Run with: docker compose exec mongo mongosh repair /db/queries_mongo.js

// Cases sent to a human, urgent ones first (the query the assignment asks for).
print("--- Cases sent to a human");
db.decisions.find({ needs_human: true, resolved: false }).sort({ priority: -1, at: 1 })
  .forEach(d => printjson(d));

// One saved call: the transcript and the final details as JSON.
print("--- One saved call");
printjson(db.transcripts.findOne({ visit_id: 5 }));

// One customer reply next to the JSON taken from it.
print("--- One reply and its JSON");
printjson(db.extractions.findOne({ visit_id: 3, "json.intent": { $ne: "not_home" } }));
