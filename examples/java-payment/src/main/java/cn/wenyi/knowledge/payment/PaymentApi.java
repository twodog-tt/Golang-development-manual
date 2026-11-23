package cn.wenyi.knowledge.payment;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.UUID;
import java.util.concurrent.Semaphore;
import java.util.function.Supplier;
import org.springframework.core.env.Environment;
import org.springframework.http.ProblemDetail;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

@RestController
public class PaymentApi {
    public record ReserveRequest(@NotBlank @Pattern(regexp = "[A-Za-z0-9_-]{1,64}") String idempotencyKey,
                                 @NotNull Object amount) {}
    private final PaymentService payments;
    private final OutboxPublisher publisher;
    private final String alpha;
    private final String beta;
    private final String internal;
    private final Semaphore admission = new Semaphore(16);

    public PaymentApi(PaymentService payments, OutboxPublisher publisher, Environment env) {
        this.payments = payments;
        this.publisher = publisher;
        alpha = env.getRequiredProperty("lab.token-alpha");
        beta = env.getRequiredProperty("lab.token-beta");
        internal = env.getRequiredProperty("lab.internal-token");
        if (alpha.length() < 16 || beta.length() < 16 || internal.length() < 16
                || alpha.equals(beta) || alpha.equals(internal) || beta.equals(internal)) {
            throw new IllegalArgumentException("Use three distinct local tokens of at least 16 characters");
        }
    }

    @PostMapping("/payments")
    PaymentService.Payment reserve(@Valid @RequestBody ReserveRequest request, HttpServletRequest http) {
        String merchant = merchant(http);
        AtomicAmount amount = AtomicAmount.parse(request.amount());
        return bounded(() -> payments.reserve(merchant, request.idempotencyKey(), amount));
    }

    @GetMapping("/payments/by-key")
    PaymentService.Payment byKey(@RequestParam String key, HttpServletRequest http) {
        String merchant = merchant(http);
        return bounded(() -> payments.byKey(merchant, key));
    }

    @GetMapping("/payments/{id}")
    PaymentService.Payment get(@PathVariable UUID id, HttpServletRequest http) {
        String merchant = merchant(http);
        return bounded(() -> payments.get(merchant, id));
    }

    @PostMapping("/payments/{id}/capture")
    PaymentService.Payment capture(@PathVariable UUID id, HttpServletRequest http) {
        String merchant = merchant(http);
        return bounded(() -> payments.capture(merchant, id));
    }

    @PostMapping("/payments/{id}/release")
    PaymentService.Payment release(@PathVariable UUID id, HttpServletRequest http) {
        String merchant = merchant(http);
        return bounded(() -> payments.release(merchant, id));
    }

    @GetMapping("/account")
    PaymentService.Account account(HttpServletRequest http) {
        String merchant = merchant(http);
        return bounded(() -> payments.account(merchant));
    }

    @PostMapping("/internal/dispatch")
    OutboxPublisher.Dispatch dispatch(HttpServletRequest http) {
        if (!same(http.getHeader("Authorization"), "Bearer " + internal)) throw new LabException(401, "unauthorized");
        return bounded(publisher::dispatchOnce);
    }

    private String merchant(HttpServletRequest request) {
        String value = request.getHeader("Authorization");
        if (same(value, "Bearer " + alpha)) return "alpha";
        if (same(value, "Bearer " + beta)) return "beta";
        throw new LabException(401, "unauthorized");
    }

    private static boolean same(String left, String right) {
        return left != null && MessageDigest.isEqual(left.getBytes(StandardCharsets.UTF_8), right.getBytes(StandardCharsets.UTF_8));
    }

    private <T> T bounded(Supplier<T> action) {
        if (!admission.tryAcquire()) throw new LabException(429, "busy");
        try { return action.get(); } finally { admission.release(); }
    }
}

@RestControllerAdvice
class ApiErrors {
    @ExceptionHandler(LabException.class)
    ProblemDetail business(LabException error) {
        return ProblemDetail.forStatusAndDetail(HttpStatusCode.valueOf(error.status()), error.getMessage());
    }

    @ExceptionHandler({MethodArgumentNotValidException.class, HttpMessageNotReadableException.class,
                      MethodArgumentTypeMismatchException.class})
    ProblemDetail invalid(Exception ignored) {
        return ProblemDetail.forStatusAndDetail(HttpStatusCode.valueOf(422), "invalid_request");
    }
}
