package cn.wenyi.knowledge.payment;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.UUID;
import org.springframework.core.env.Environment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class OutboxPublisher {
    private record Claim(String eventId, String payload, UUID token) {}
    public record Dispatch(int published, int failed) {}
    private final JdbcTemplate jdbc;
    private final TransactionTemplate transactions;
    private final URI receiver;
    private final String receiverToken;
    private final boolean crashAfterAccept;
    private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).build();

    public OutboxPublisher(JdbcTemplate jdbc, PlatformTransactionManager manager, Environment env) {
        this.jdbc = jdbc;
        this.transactions = new TransactionTemplate(manager);
        this.transactions.setTimeout(5);
        receiver = URI.create(env.getRequiredProperty("lab.consumer-url"));
        if (!"http".equals(receiver.getScheme()) || !"127.0.0.1".equals(receiver.getHost()) || receiver.getUserInfo() != null) {
            throw new IllegalArgumentException("Receiver must be an HTTP loopback fixture");
        }
        receiverToken = env.getRequiredProperty("lab.consumer-token");
        crashAfterAccept = env.getProperty("lab.crash-after-accept", Boolean.class, false);
        if (crashAfterAccept && !env.getProperty("lab.allow-faults", Boolean.class, false)) {
            throw new IllegalArgumentException("Crash injection requires explicit lab.allow-faults");
        }
    }

    public Dispatch dispatchOnce() {
        UUID token = UUID.randomUUID();
        Claim claim = transactions.execute(status -> jdbc.query("""
            WITH next AS (
              SELECT event_id FROM lab_outbox WHERE published_at IS NULL AND NOT blocked
                AND (lease_until IS NULL OR lease_until<clock_timestamp())
              ORDER BY created_at,event_id FOR UPDATE SKIP LOCKED LIMIT 1
            )
            UPDATE lab_outbox o SET lease_token=?,lease_until=clock_timestamp()+interval '2 seconds',attempts=attempts+1
            FROM next WHERE o.event_id=next.event_id RETURNING o.event_id,o.payload::text
            """, (row, index) -> new Claim(row.getString(1), row.getString(2), token), token).stream().findFirst().orElse(null));
        if (claim == null) return new Dispatch(0, 0);
        try {
            HttpRequest request = HttpRequest.newBuilder(receiver).timeout(Duration.ofSeconds(2))
                .header("Content-Type", "application/json").header("X-Lab-Key", receiverToken)
                .POST(HttpRequest.BodyPublishers.ofString(claim.payload())).build();
            int code = client.send(request, HttpResponse.BodyHandlers.discarding()).statusCode();
            if (code < 200 || code >= 300) return failed(claim, "HTTP_" + code, code >= 400 && code < 500 && code != 408 && code != 429);
            // A real process death after receiver commit but before Outbox acknowledgement.
            if (crashAfterAccept) Runtime.getRuntime().halt(86);
            int acknowledged = jdbc.update("""
                UPDATE lab_outbox SET published_at=clock_timestamp(),lease_token=NULL,lease_until=NULL,last_error=NULL
                WHERE event_id=? AND lease_token=? AND published_at IS NULL
                """, claim.eventId(), claim.token());
            return new Dispatch(acknowledged, 0);
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            return failed(claim, "INTERRUPTED", false);
        } catch (IOException error) { return failed(claim, "UNKNOWN_HTTP_RESULT", false); }
    }

    private Dispatch failed(Claim claim, String code, boolean permanent) {
        jdbc.update("""
            UPDATE lab_outbox SET lease_token=NULL,lease_until=NULL,last_error=?,blocked=(? OR attempts>=5)
            WHERE event_id=? AND lease_token=? AND published_at IS NULL
            """, code, permanent, claim.eventId(), claim.token());
        return new Dispatch(0, 1);
    }
}
