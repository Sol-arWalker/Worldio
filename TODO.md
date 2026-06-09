# TODO - E2EE client crypto flow (ciphertext + per-device encrypted keys)

## Plan checkpoints
- [ ] Inspect existing chat E2EE backend schema + endpoints
- [x] Inspect existing frontend chat JS crypto (if any). Replace placeholder demo.

- [x] Implement client-side flow:

  - [ ] Generate per-device asymmetric keys (or load from storage)
  - [ ] Register/refresh device public keys via API
  - [ ] For each outgoing message:
    - [ ] Generate random symmetric message key
    - [ ] Encrypt payload => ciphertext (+ iv if needed)
    - [ ] Fetch recipient active device public keys
    - [ ] Encrypt symmetric message key separately for each recipient device
    - [ ] POST encrypted payload + per-device encrypted keys
  - [ ] For incoming messages:
    - [ ] Pick correct encrypted_key for current device
    - [ ] Decrypt symmetric key, then decrypt ciphertext
- [ ] Wire UI to real backend message list and send.
- [ ] Add lightweight client protocol versioning fields to payload.
- [ ] Manual test: login as A/B, verify message only decrypts client-side.

## Current repo state (observed)
- Chat backend already has models/endpoints for:
  - Message(ciphertext, iv, message_type)
  - EncryptedMessageKey(message, recipient_device, encrypted_key)
  - UserDeviceKey(user, device_id, public_key, is_active)
- Frontend chat.html currently uses a hard-coded seeded demo stream (no API calls / no crypto).

