🔧 **Ready to build**

**In one line:** Make commit, push and prod verification a deterministic final step for all code-changing agents

| | |
|---|---|
| From | Chat with Muse: Chat window 2026-10-27 22:05Z |
| When | 2026-10-27 |
| Chat | `c9a881cd-2504-4f11-8d8a-6d475535e358` (claude-main) |
| Sent | 2026-10-27T22:05:46.993+00:00 to 2026-10-27T23:33:51.388+00:00 |
| Kind | ask |
| Owner | unknown |
| Routed here because | fallback |

The coordinator, all workers and any agent that changes code must end with a deterministic, non-optional commit, push to main and production verification (and publish where applicable). Done when no agent run can finish without its work on main and verified live.

**What was said**
> ensure the coordinator itself all workers any agent that changes code has the final step deterministic of committing pushing verifying in prod. not optional.



- [ ] Do it, or close this with why it is not happening

<details><summary>Source</summary>

- Chat: `c9a881cd-2504-4f11-8d8a-6d475535e358` at 2026-10-27T22:05:46.993+00:00
- Request ids: `b46861b7-80b2-495c-827c-7f15b6a73332`, `8ce83ba4-4044-418f-9e16-97d5c8516370`, `f4dc6152-2403-4739-a163-e593c0761ce0`, `db240dd9-4152-4a05-8bac-53d63f79dfd9`, `922b2b75-6b27-4817-b736-826ddaea518a`, `19b10a39-883a-4090-928a-21877535cd04`, `95db9728-bc22-4640-840e-6fefc4857652`, `4f149189-7bbc-4786-bf3d-4607ac92e409`, `4fe994f0-64ca-49f8-bbc1-a3c286514688`, `931c03f7-090f-40d5-a3ff-3fcd3ea60438`, `745356c2-8e24-4c90-bfb1-79538a6d26c3`, `13fdf801-ef40-4adf-a355-295c40563bb6`, `fa35536a-57a8-4a7d-95a3-7dd6a4493e48`, `ae427f8a-6f7f-432d-beff-3710466e2054`, `6113f970-2d1b-4229-b47d-cfe9ca2aaff1`, `6e3517fd-ed60-460b-9dd7-6503fde21d15`, `2ce38f3a-601a-40bb-9290-1ec2fc6bcd5c`, `c7fda5da-a351-4d25-a3b3-08864d1d2e66`, `a8c18250-b052-4ce6-a4fe-021b120e574d`, `a757f1e7-56e3-42f8-b011-cf6c5519e5d4`, `20ad7e4a-c859-4dde-8cb9-691659a5d984`, `566759a7-60a8-4785-b8ce-80144406f43f`, `98539e9f-98e8-46da-a766-11b5b723aa5b`, `09482f9e-dd0d-4dfe-b5fd-de53550289d1`, `fe90c497-cbc2-4515-98bb-2827ce7fc899`, `438eb3ad-5ec0-4f7d-97d9-7b412e8011c6`, `b7de935e-76d4-4234-8edd-27090df50a8f`, `543bd5b1-40e6-466f-b437-54899c13938e`, `69877000-896f-49ba-a683-41fa4a6b176b`, `c3197396-5a1c-4b41-b0bb-09e6c707ed67`, `9d179ba7-0222-43cd-aa62-9436a78bb8c5`, `e1327dfa-7a15-4278-a793-b60c777f6125`, `d15cd484-3390-4f9b-ad75-67cd155d2642`, `a0c5eaf9-ea90-47e6-8574-d1bcfca02317`
- Source id: `req-b46861b7-80b2-495c-827c-7f15b6a73332`

</details>

<!-- intake:requests:ce03c5f3e2-make-commit-push-and-prod-verification -->
<!-- req:b46861b7-80b2-495c-827c-7f15b6a73332,8ce83ba4-4044-418f-9e16-97d5c8516370,f4dc6152-2403-4739-a163-e593c0761ce0,db240dd9-4152-4a05-8bac-53d63f79dfd9,922b2b75-6b27-4817-b736-826ddaea518a,19b10a39-883a-4090-928a-21877535cd04,95db9728-bc22-4640-840e-6fefc4857652,4f149189-7bbc-4786-bf3d-4607ac92e409,4fe994f0-64ca-49f8-bbc1-a3c286514688,931c03f7-090f-40d5-a3ff-3fcd3ea60438,745356c2-8e24-4c90-bfb1-79538a6d26c3,13fdf801-ef40-4adf-a355-295c40563bb6,fa35536a-57a8-4a7d-95a3-7dd6a4493e48,ae427f8a-6f7f-432d-beff-3710466e2054,6113f970-2d1b-4229-b47d-cfe9ca2aaff1,6e3517fd-ed60-460b-9dd7-6503fde21d15,2ce38f3a-601a-40bb-9290-1ec2fc6bcd5c,c7fda5da-a351-4d25-a3b3-08864d1d2e66,a8c18250-b052-4ce6-a4fe-021b120e574d,a757f1e7-56e3-42f8-b011-cf6c5519e5d4,20ad7e4a-c859-4dde-8cb9-691659a5d984,566759a7-60a8-4785-b8ce-80144406f43f,98539e9f-98e8-46da-a766-11b5b723aa5b,09482f9e-dd0d-4dfe-b5fd-de53550289d1,fe90c497-cbc2-4515-98bb-2827ce7fc899,438eb3ad-5ec0-4f7d-97d9-7b412e8011c6,b7de935e-76d4-4234-8edd-27090df50a8f,543bd5b1-40e6-466f-b437-54899c13938e,69877000-896f-49ba-a683-41fa4a6b176b,c3197396-5a1c-4b41-b0bb-09e6c707ed67,9d179ba7-0222-43cd-aa62-9436a78bb8c5,e1327dfa-7a15-4278-a793-b60c777f6125,d15cd484-3390-4f9b-ad75-67cd155d2642,a0c5eaf9-ea90-47e6-8574-d1bcfca02317 -->
