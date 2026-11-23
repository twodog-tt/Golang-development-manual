package cn.wenyi.knowledge.payment;

import static org.junit.jupiter.api.Assertions.*;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.TreeSet;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;

class LanguageConcurrencyTest {
    @Test void amountHasOneCanonicalRepresentationAndAnExplicitRange() {
        assertEquals(42, AtomicAmount.parse("42").value());
        assertEquals(1_000_000_000_000_000_000L, AtomicAmount.parse("1000000000000000000").value());
        Object[] bad = {0, 1, 1.2, "0", "-1", "+1", "01", "1.0", "1e2", " 1", "1 ",
            "1000000000000000001", "9999999999999999999", "", null};
        for (Object value : bad) assertThrows(LabException.class, () -> AtomicAmount.parse(value));
        assertThrows(LabException.class, () -> new AtomicAmount(0));
    }

    @Test void decimalEqualityDependsOnTheChosenCollectionContract() {
        BigDecimal a = new BigDecimal("1.0"), b = new BigDecimal("1.00");
        assertNotEquals(a, b);
        assertEquals(0, a.compareTo(b));
        var hash = new HashMap<BigDecimal, String>();
        hash.put(a, "first"); hash.put(b, "second");
        var sorted = new TreeSet<BigDecimal>(); sorted.add(a); sorted.add(b);
        assertEquals(2, hash.size()); assertEquals(1, sorted.size());
        assertThrows(ArithmeticException.class, () -> new BigDecimal("1.001").setScale(2));
    }

    @Test void latchPublishesPlainFieldsAndAtomicUpdateKeepsAllIncrements() throws Exception {
        class Box { int result; }
        Box box = new Box();
        CountDownLatch published = new CountDownLatch(1);
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var writer = executor.submit(() -> { box.result = 42; published.countDown(); });
            assertTrue(published.await(3, TimeUnit.SECONDS));
            assertEquals(42, box.result); writer.get(3, TimeUnit.SECONDS);
            AtomicInteger total = new AtomicInteger();
            var tasks = java.util.stream.IntStream.range(0, 8)
                .mapToObj(i -> executor.submit(() -> { for (int n = 0; n < 1000; n++) total.incrementAndGet(); })).toList();
            for (var task : tasks) task.get(3, TimeUnit.SECONDS);
            assertEquals(8000, total.get());
        }
    }

    @Test void boundedExecutorRejectsInsteadOfAccumulatingUnboundedWork() throws Exception {
        CountDownLatch started = new CountDownLatch(1), release = new CountDownLatch(1);
        var executor = new ThreadPoolExecutor(1, 1, 0, TimeUnit.SECONDS,
            new ArrayBlockingQueue<>(1), new ThreadPoolExecutor.AbortPolicy());
        try {
            var first = executor.submit(() -> { started.countDown(); try { release.await(); }
                catch (InterruptedException error) { Thread.currentThread().interrupt(); } });
            assertTrue(started.await(3, TimeUnit.SECONDS));
            var queued = executor.submit(() -> 2);
            assertThrows(RejectedExecutionException.class, () -> executor.submit(() -> 3));
            release.countDown(); first.get(3, TimeUnit.SECONDS); assertEquals(2, queued.get(3, TimeUnit.SECONDS));
        } finally { release.countDown(); executor.shutdownNow(); assertTrue(executor.awaitTermination(3, TimeUnit.SECONDS)); }
    }

    @Test void completableFutureTimeoutDoesNotStopItsSupplier() throws Exception {
        CountDownLatch started = new CountDownLatch(1), release = new CountDownLatch(1), completed = new CountDownLatch(1);
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var result = CompletableFuture.supplyAsync(() -> {
                started.countDown();
                try { release.await(); return 42; }
                catch (InterruptedException error) { Thread.currentThread().interrupt(); throw new RuntimeException(error); }
                finally { completed.countDown(); }
            }, executor);
            try {
                assertTrue(started.await(3, TimeUnit.SECONDS));
                assertThrows(TimeoutException.class, () -> result.get(10, TimeUnit.MILLISECONDS));
                assertTrue(result.cancel(true));
                assertEquals(1, completed.getCount()); // CompletableFuture cancellation does not interrupt the supplier.
            } finally { release.countDown(); }
            assertTrue(completed.await(3, TimeUnit.SECONDS));
        }
    }

    @Test void virtualThreadsStillNeedAResourceBudgetAndCooperativeCancellation() throws Exception {
        Semaphore budget = new Semaphore(2);
        CountDownLatch entered = new CountDownLatch(2), release = new CountDownLatch(1);
        CountDownLatch started = new CountDownLatch(12), exited = new CountDownLatch(12);
        AtomicInteger active = new AtomicInteger(), maximum = new AtomicInteger();
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var tasks = java.util.stream.IntStream.range(0, 12).mapToObj(i -> executor.submit(() -> {
                boolean acquired = false;
                started.countDown();
                try {
                    budget.acquire(); acquired = true;
                    int count = active.incrementAndGet(); maximum.accumulateAndGet(count, Math::max);
                    entered.countDown(); release.await();
                } catch (InterruptedException error) { Thread.currentThread().interrupt(); }
                finally {
                    if (acquired) { active.decrementAndGet(); budget.release(); }
                    exited.countDown();
                }
            })).toList();
            try {
                assertTrue(entered.await(3, TimeUnit.SECONDS));
                assertTrue(started.await(3, TimeUnit.SECONDS));
                for (var task : tasks) task.cancel(true);
            } finally { release.countDown(); }
            // Cancelled Future state is not proof that the task's finally block has finished.
            assertTrue(exited.await(3, TimeUnit.SECONDS));
        }
        assertEquals(2, maximum.get()); assertEquals(0, active.get()); assertEquals(2, budget.availablePermits());
    }
}
