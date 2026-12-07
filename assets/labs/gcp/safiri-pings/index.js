// Safiri Freight truck-ping processor — training function for Upepo Labs (GCP Lab 6).
// Triggered by messages on the Pub/Sub topic "truck-pings". All data is fictional.
//
// A ping looks like: {"truck":"KDA 412M","lat":-1.2921,"lng":36.8219,"speed":62}
// If a message can't be read, the function throws. With --retry set, Pub/Sub
// then redelivers it again and again: the "poison message" problem.

const functions = require("@google-cloud/functions-framework");

functions.cloudEvent("processPing", (cloudEvent) => {
  const message = cloudEvent.data.message;
  const text = Buffer.from(message.data || "", "base64").toString();
  const ping = JSON.parse(text); // throws on anything that isn't JSON

  if (typeof ping.lat !== "number" || typeof ping.lng !== "number") {
    throw new Error(`invalid coordinates in message ${message.messageId}: ${text}`);
  }

  const alert = ping.speed > 80 ? " SPEEDING" : "";
  console.log(`[ping] truck=${ping.truck} lat=${ping.lat} lng=${ping.lng} speed=${ping.speed}${alert} id=${message.messageId}`);
});
