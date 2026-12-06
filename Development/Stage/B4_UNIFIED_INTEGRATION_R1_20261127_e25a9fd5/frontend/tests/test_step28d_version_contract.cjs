"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const frontend = path.resolve(__dirname, "..");

const ts = require(
    path.join(frontend, "node_modules", "typescript")
);

const apiSource = fs.readFileSync(
    path.join(frontend, "src", "services", "decision-api.ts"),
    "utf8"
);

const pageSource = fs.readFileSync(
    path.join(frontend, "src", "pages", "decision-outcome", "index.tsx"),
    "utf8"
);

const compiled = ts.transpileModule(apiSource, {
    compilerOptions: {
        module: ts.ModuleKind.CommonJS,
        target: ts.ScriptTarget.ES2017
    }
});

const calls = [];
const moduleObject = { exports: {} };

const privacyModule = {exports:{}};
vm.runInNewContext(ts.transpileModule(fs.readFileSync(path.join(frontend,'src/services/relationship-privacy.ts'),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2017}}).outputText,{module:privacyModule,exports:privacyModule.exports});
const fakeRequire = (name) => {
    if (name === './relationship-privacy') return privacyModule.exports;
    if (name === "./api-client") {
        return {
            authenticatedRequest: async (url, method, payload) => {
                calls.push({
                    url,
                    method,
                    payload: JSON.parse(JSON.stringify(payload))
                });
                return { outcome_revision: 2 };
            }
        };
    }

    if (name === "./couple-api") {
        return {
            getMyCouple: async () => ({ status: "active" })
        };
    }

    throw new Error("Unexpected import: " + name);
};

vm.runInNewContext(
    compiled.outputText,
    {
        module: moduleObject,
        exports: moduleObject.exports,
        require: fakeRequire
    },
    { filename: "decision-api.contract.js", timeout: 10000 }
);

const api = moduleObject.exports;
const caseId = "11111111-1111-4111-8111-111111111111";

async function rejectsLocally(fn) {
    const before = calls.length;
    let rejected = false;

    try {
        await fn();
    } catch {
        rejected = true;
    }

    assert.equal(rejected, true);
    assert.equal(calls.length, before);
}

async function main() {
    await api.submitMyOutcomeConfirmation(
        caseId, "confirmed", 2
    );

    await api.submitMyOutcomeConfirmation(
        caseId, "disputed", 1
    );

    await api.submitMyOutcomeFeedback(
        caseId, 4, "maybe", false, 2
    );

    assert.equal(calls.length, 3);

    assert.deepEqual(calls[0], {
        url: `/api/v1/decisions/${caseId}/outcome/confirmation`,
        method: "POST",
        payload: {
            confirmation: "confirmed",
            expected_revision: 2
        }
    });

    assert.deepEqual(calls[1], {
        url: `/api/v1/decisions/${caseId}/outcome/confirmation`,
        method: "POST",
        payload: {
            confirmation: "disputed",
            expected_revision: 1
        }
    });

    assert.deepEqual(calls[2], {
        url: `/api/v1/decisions/${caseId}/outcome/feedback`,
        method: "POST",
        payload: {
            satisfaction_score: 4,
            would_repeat: "maybe",
            resolved: false,
            expected_revision: 2
        }
    });

    console.log("CONFIRMATION_JSON: PASS");
    console.log("DISPUTE_JSON: PASS");
    console.log("FEEDBACK_JSON: PASS");

    for (const version of [0, -1, 1.5, null, undefined]) {
        await rejectsLocally(() =>
            api.submitMyOutcomeConfirmation(
                caseId, "confirmed", version
            )
        );
    }

    for (const version of [0, -1, 1.5, null, undefined]) {
        await rejectsLocally(() =>
            api.submitMyOutcomeFeedback(
                caseId, 4, null, null, version
            )
        );
    }

    console.log("INVALID_VERSIONS_REJECTED: PASS");

    const requiredPageSnippets = [
        "const submittedOutcome = await guard.run(() => submitDecisionOutcome(",
        "caseId, 'confirmed', submittedOutcome.outcome_revision)",
        "caseId, answer, expectedRevision)",
        "const revisedOutcome = await guard.run(() => reviseDecisionOutcome(",
        "caseId, 'confirmed', revisedOutcome.outcome_revision)",
        "feedbackResolved, expectedRevision"
    ];

    for (const snippet of requiredPageSnippets) {
        assert(
            pageSource.includes(snippet),
            "Missing page version contract: " + snippet
        );
    }

    console.log("FOUR_PAGE_CALL_SITES: PASS");
    console.log("ACTUAL_NETWORK_REQUESTS: 0");
    console.log("STATUS: PASS - PERMANENT FRONTEND CONTRACT");
}

main().catch(error => {
    console.error(error);
    console.error("STATUS: FAIL - PERMANENT FRONTEND CONTRACT");
    process.exitCode = 1;
});
