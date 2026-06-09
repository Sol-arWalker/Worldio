# E2EE client crypto flow notes (matches existing backend scheme)

## Backend scheme used
- `Message`: stores `ciphertext` (+ `iv`) and `message_type`
- `EncryptedMessageKey`: stores per-recipient/per-device `encrypted_key`
- `UserDeviceKey`: per user+device stores device public key

Client must:
1) Have a persistent device keypair (private key stays on the device).
2) Register the device public key server-side (endpoint may be missing; implement if so).
3) For each outgoing message:
   - Generate random symmetric key `Kmsg`
   - Encrypt plaintext => `ciphertext` and `iv` using AEAD (AES-GCM)
   - Fetch recipient active device public keys
   - Encrypt `Kmsg` for each device => `encrypted_key`
   - POST `{conversation_id, message_type, ciphertext, iv, recipient_device_keys}`
4) For each incoming message:
   - Find `encrypted_key` entry for this device
   - Decrypt `Kmsg`
   - Decrypt `ciphertext`

## Important backend constraint
Current backend does NOT yet expose an endpoint for uploading/registering the current device public key.
If missing, add an endpoint that upserts `UserDeviceKey` by (user, device_id).

## Crypto choices (browser)
- Key agreement: use RSA-OAEP or ECIES-like via WebCrypto
  - Simpler for MVP: RSA-OAEP (generate RSA keypair; store public key in `public_key` PEM/base64)
- Symmetric message encryption: AES-GCM
  - store `iv` as base64
  - store `ciphertext` as base64

## Device ID
- Generate random stable `device_id` on first run
- Store alongside private key in IndexedDB

## Payload format
- `ciphertext` string = base64(AES-GCM output)
- `iv` string = base64(12-byte IV)
- `encrypted_key` string = base64(RSA-OAEP(Kmsg))

