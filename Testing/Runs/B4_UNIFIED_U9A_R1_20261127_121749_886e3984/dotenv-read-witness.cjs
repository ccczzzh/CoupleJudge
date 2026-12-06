
const fs = require('fs');
const path = require('path');
const { fileURLToPath } = require('url');

const original = fs.readFileSync;

const expected = path.resolve(
    process.env.BTWN_U9_PROBE_FILE
).toLowerCase();

fs.readFileSync = function(file, ...args) {
    const value = original.call(this, file, ...args);

    let actual = file;

    if (file instanceof URL) {
        actual = fileURLToPath(file);
    }

    if (Buffer.isBuffer(actual)) {
        actual = actual.toString();
    }

    if (
        typeof actual === 'string' &&
        path.resolve(actual).toLowerCase() === expected
    ) {
        fs.appendFileSync(
            process.env.BTWN_U9_PROBE_LOG,
            'DOTENV_FIXTURE_READ\n'
        );
    }

    return value;
};
