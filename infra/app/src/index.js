const os = require("os");
const app = require("./app");

const PORT = process.env.PORT || 3000;
const INSTANCE_NAME = process.env.INSTANCE_NAME || os.hostname();

app.listen(PORT, () => {
  console.log(`[${INSTANCE_NAME}] app listening on port ${PORT}`);
});
