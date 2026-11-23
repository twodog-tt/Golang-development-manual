package cn.wenyi.knowledge.payment;

import java.util.UUID;
import org.springframework.dao.EmptyResultDataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class PaymentService {
    public record Payment(UUID id, String merchant, String idempotencyKey, String amount, String currency, String state) {}
    public record Account(String available, String reserved, String captured, String openingBalance) {}
    private static final RowMapper<Payment> PAYMENT = (row, index) -> new Payment(
        row.getObject("id", UUID.class), row.getString("merchant"), row.getString("idempotency_key"),
        row.getString("amount"), row.getString("currency"), row.getString("state"));
    private final JdbcTemplate jdbc;

    public PaymentService(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @Transactional(timeout = 5)
    public Payment reserve(String merchant, String key, AtomicAmount amount) {
        if (key == null || !key.matches("[A-Za-z0-9_-]{1,64}")) throw new LabException(422, "invalid_key");
        int inserted = jdbc.update("""
            INSERT INTO lab_payments(id,merchant,idempotency_key,amount,currency,state)
            VALUES (?, ?, ?, ?, 'LABUSD', 'RESERVED')
            ON CONFLICT (merchant,idempotency_key) DO NOTHING
            """, UUID.randomUUID(), merchant, key, amount.value());
        Payment payment = jdbc.queryForObject(
            "SELECT * FROM lab_payments WHERE merchant=? AND idempotency_key=? FOR UPDATE", PAYMENT, merchant, key);
        if (payment == null) throw new IllegalStateException("missing payment after insert");
        if (!payment.amount().equals(Long.toString(amount.value()))) throw new LabException(409, "idempotency_conflict");
        if (inserted == 0) return payment;
        int reserved = jdbc.update("""
            UPDATE lab_accounts SET available=available-?,reserved=reserved+?
            WHERE merchant=? AND available>=?
            """, amount.value(), amount.value(), merchant, amount.value());
        if (reserved != 1) throw new LabException(409, "insufficient_funds");
        appendEvent(payment);
        return payment;
    }

    @Transactional(timeout = 5)
    public Payment capture(String merchant, UUID id) { return finish(merchant, id, "CAPTURED"); }

    @Transactional(timeout = 5)
    public Payment release(String merchant, UUID id) { return finish(merchant, id, "RELEASED"); }

    private Payment finish(String merchant, UUID id, String target) {
        Payment current = find(merchant, id, true);
        if (current.state().equals(target)) return current;
        if (!current.state().equals("RESERVED")) throw new LabException(409, "terminal_state_conflict");
        long amount = Long.parseLong(current.amount());
        String sql = target.equals("CAPTURED")
            ? "UPDATE lab_accounts SET reserved=reserved-?,captured=captured+? WHERE merchant=? AND reserved>=?"
            : "UPDATE lab_accounts SET reserved=reserved-?,available=available+? WHERE merchant=? AND reserved>=?";
        if (jdbc.update(sql, amount, amount, merchant, amount) != 1) throw new IllegalStateException("reservation mismatch");
        jdbc.update("UPDATE lab_payments SET state=? WHERE id=? AND merchant=?", target, id, merchant);
        Payment result = new Payment(current.id(), merchant, current.idempotencyKey(), current.amount(), current.currency(), target);
        appendEvent(result);
        return result;
    }

    private void appendEvent(Payment payment) {
        String eventId = payment.id() + ":" + payment.state();
        jdbc.update("""
            INSERT INTO lab_outbox(event_id,payment_id,merchant,payload)
            VALUES (?, ?, ?, jsonb_build_object('eventId',?::text,'merchant',?::text,
                'paymentId',?::text,'amount',?::text,'currency','LABUSD','state',?::text))
            """, eventId, payment.id(), payment.merchant(), eventId, payment.merchant(),
            payment.id().toString(), payment.amount(), payment.state());
    }

    @Transactional(readOnly = true, timeout = 5)
    public Payment get(String merchant, UUID id) { return find(merchant, id, false); }

    @Transactional(readOnly = true, timeout = 5)
    public Payment byKey(String merchant, String key) {
        try {
            return jdbc.queryForObject("SELECT * FROM lab_payments WHERE merchant=? AND idempotency_key=?", PAYMENT, merchant, key);
        } catch (EmptyResultDataAccessException error) { throw new LabException(404, "not_found"); }
    }

    @Transactional(readOnly = true, timeout = 5)
    public Account account(String merchant) {
        return jdbc.queryForObject("SELECT * FROM lab_accounts WHERE merchant=?", (row, index) -> new Account(
            row.getString("available"), row.getString("reserved"), row.getString("captured"), row.getString("opening_balance")), merchant);
    }

    private Payment find(String merchant, UUID id, boolean lock) {
        try {
            return jdbc.queryForObject("SELECT * FROM lab_payments WHERE merchant=? AND id=?" + (lock ? " FOR UPDATE" : ""), PAYMENT, merchant, id);
        } catch (EmptyResultDataAccessException error) { throw new LabException(404, "not_found"); }
    }
}
