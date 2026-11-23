package cn.wenyi.knowledge.payment;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import java.util.concurrent.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.NONE)
@Import(PaymentIT.Probes.class)
class PaymentIT {
    @DynamicPropertySource static void database(DynamicPropertyRegistry properties) {
        properties.add("lab.jdbc-url", () -> required("LAB_TEST_JDBC_URL"));
        properties.add("lab.db-user", () -> required("LAB_DB_USER"));
        properties.add("lab.db-password", () -> required("LAB_DB_PASSWORD"));
        properties.add("lab.token-alpha", () -> "test-alpha-token-123456");
        properties.add("lab.token-beta", () -> "test-beta-token-123456");
        properties.add("lab.internal-token", () -> "test-internal-token-123456");
    }
    private static String required(String key) {
        String value = System.getenv(key);
        if (value == null || value.isBlank()) throw new IllegalStateException(key + " is required; run verify.py");
        return value;
    }
    @Autowired PaymentService payments;
    @Autowired JdbcTemplate jdbc;
    @Autowired TransactionProbe probe;

    @BeforeEach void reset() {
        jdbc.execute("DROP TRIGGER IF EXISTS fail_event ON lab_outbox");
        jdbc.execute("TRUNCATE lab_outbox,lab_payments");
        jdbc.update("UPDATE lab_accounts SET available=100,reserved=0,captured=0");
        jdbc.execute("CREATE TABLE IF NOT EXISTS lab_tx_probe (value integer NOT NULL)");
        jdbc.execute("TRUNCATE lab_tx_probe");
    }

    @Test void concurrentDuplicateReservesExactlyOnceAndDetectsChangedIntent() throws Exception {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var start = new CountDownLatch(1);
            var requests = java.util.stream.IntStream.range(0, 8).mapToObj(i -> executor.submit(() -> {
                start.await(); return payments.reserve("alpha", "same", new AtomicAmount(30)).id();
            })).toList();
            start.countDown();
            var ids = new java.util.HashSet<>();
            for (var request : requests) ids.add(request.get(10, TimeUnit.SECONDS));
            assertEquals(1, ids.size());
        }
        assertEquals("70", payments.account("alpha").available());
        assertEquals(1, count("lab_payments")); assertEquals(1, count("lab_outbox"));
        assertEquals(409, assertThrows(LabException.class,
            () -> payments.reserve("alpha", "same", new AtomicAmount(31))).status());
    }

    @Test void competingReservationsCannotOverspendAndLoserLeavesNoOrder() throws Exception {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var start = new CountDownLatch(1);
            var requests = List.of("one", "two").stream().map(key -> executor.submit(() -> {
                start.await();
                try { payments.reserve("alpha", key, new AtomicAmount(70)); return 200; }
                catch (LabException error) { return error.status(); }
            })).toList();
            start.countDown();
            var statuses = new java.util.ArrayList<Integer>();
            for (var request : requests) statuses.add(request.get(10, TimeUnit.SECONDS));
            assertEquals(List.of(200, 409), statuses.stream().sorted().toList());
        }
        assertEquals("30", payments.account("alpha").available());
        assertEquals("70", payments.account("alpha").reserved());
        assertEquals(1, count("lab_payments")); assertEquals(1, count("lab_outbox"));
    }

    @Test void captureAndReleaseRaceHasOnlyOneTerminalState() throws Exception {
        var payment = payments.reserve("alpha", "terminal", new AtomicAmount(40));
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var start = new CountDownLatch(1);
            var capture = executor.submit(() -> finish(start, payment.id(), true));
            var release = executor.submit(() -> finish(start, payment.id(), false));
            start.countDown();
            assertEquals(List.of(200, 409), java.util.stream.Stream.of(
                capture.get(10, TimeUnit.SECONDS), release.get(10, TimeUnit.SECONDS)).sorted().toList());
        }
        var end = payments.get("alpha", payment.id());
        if (end.state().equals("CAPTURED")) {
            assertEquals(end, payments.capture("alpha", end.id()));
            assertEquals("40", payments.account("alpha").captured());
        } else {
            assertEquals(end, payments.release("alpha", end.id()));
            assertEquals("100", payments.account("alpha").available());
        }
        assertEquals("0", payments.account("alpha").reserved()); assertEquals(2, count("lab_outbox"));
    }
    private int finish(CountDownLatch start, java.util.UUID id, boolean capture) throws Exception {
        start.await();
        try { if (capture) payments.capture("alpha", id); else payments.release("alpha", id); return 200; }
        catch (LabException error) { return error.status(); }
    }

    @Test void merchantIsPartOfBothIdempotencyAndAuthorizationScope() {
        var alpha = payments.reserve("alpha", "same", new AtomicAmount(20));
        var beta = payments.reserve("beta", "same", new AtomicAmount(30));
        assertNotEquals(alpha.id(), beta.id());
        assertEquals(404, assertThrows(LabException.class, () -> payments.get("beta", alpha.id())).status());
        assertEquals(404, assertThrows(LabException.class, () -> payments.capture("beta", alpha.id())).status());
        assertEquals("80", payments.account("alpha").available());
    }

    @Test void failedOutboxInsertRollsBackOrderAndBalanceAndTerminalTransition() {
        var payment = payments.reserve("alpha", "before-fault", new AtomicAmount(20));
        jdbc.execute("""
            CREATE OR REPLACE FUNCTION lab_fail_event() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'injected Outbox failure'; END $$
            """);
        jdbc.execute("CREATE TRIGGER fail_event BEFORE INSERT ON lab_outbox FOR EACH ROW EXECUTE FUNCTION lab_fail_event()");
        try {
            assertThrows(org.springframework.dao.DataAccessException.class,
                () -> payments.reserve("alpha", "must-rollback", new AtomicAmount(30)));
            assertEquals(1, count("lab_payments"));
            assertEquals("80", payments.account("alpha").available());
            assertThrows(org.springframework.dao.DataAccessException.class, () -> payments.capture("alpha", payment.id()));
            assertEquals("RESERVED", payments.get("alpha", payment.id()).state());
            assertEquals("20", payments.account("alpha").reserved());
            assertEquals("0", payments.account("alpha").captured()); assertEquals(1, count("lab_outbox"));
        } finally { jdbc.execute("DROP TRIGGER fail_event ON lab_outbox"); }
    }

    @Test void proxyBoundaryAndCheckedExceptionRulesAreObservableInRealDatabase() {
        assertThrows(IllegalStateException.class, probe::externalRuntime);
        assertEquals(0, count("lab_tx_probe"));
        assertThrows(IllegalStateException.class, probe::selfInvoked);
        assertEquals(1, count("lab_tx_probe"));
        jdbc.execute("TRUNCATE lab_tx_probe");
        assertThrows(Exception.class, probe::checkedDefault);
        assertEquals(1, count("lab_tx_probe"));
        jdbc.execute("TRUNCATE lab_tx_probe");
        assertThrows(Exception.class, probe::checkedRollback);
        assertEquals(0, count("lab_tx_probe"));
    }

    private int count(String table) { return jdbc.queryForObject("SELECT count(*) FROM " + table, Integer.class); }
    @TestConfiguration static class Probes {
        @Bean TransactionProbe transactionProbe(JdbcTemplate jdbc) { return new TransactionProbe(jdbc); }
    }
    static class TransactionProbe {
        private final JdbcTemplate jdbc;
        TransactionProbe(JdbcTemplate jdbc) { this.jdbc = jdbc; }
        @Transactional public void externalRuntime() {
            assertTrue(TransactionSynchronizationManager.isActualTransactionActive());
            jdbc.update("INSERT INTO lab_tx_probe VALUES (1)"); throw new IllegalStateException("rollback");
        }
        public void selfInvoked() { inner(); }
        @Transactional public void inner() {
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            jdbc.update("INSERT INTO lab_tx_probe VALUES (1)"); throw new IllegalStateException("autocommit");
        }
        @Transactional public void checkedDefault() throws Exception {
            jdbc.update("INSERT INTO lab_tx_probe VALUES (1)"); throw new Exception("default commit");
        }
        @Transactional(rollbackFor = Exception.class) public void checkedRollback() throws Exception {
            jdbc.update("INSERT INTO lab_tx_probe VALUES (1)"); throw new Exception("explicit rollback");
        }
    }
}
