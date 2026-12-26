package vn.rikkei.devops.exportlab;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api")
public class VerificationController {
    @GetMapping("/health")
    public Map<String, String> health() {
        return Map.of("status", "UP", "service", "ss12-bai04-backend", "version", "1.0.0");
    }

    @GetMapping("/products")
    public List<Map<String, Object>> products() {
        return List.of(Map.of("id", 1, "name", "Synthetic Notebook", "price", 25000),
                Map.of("id", 2, "name", "Synthetic Pencil", "price", 5000));
    }

    // Educational observation only: these headers are NOT authentication claims.
    // Return only a fixed allowlist, never arbitrary request headers or credentials.
    @GetMapping("/verification/request-info")
    public Map<String, String> requestInfo(HttpServletRequest request) {
        Map<String, String> result = new LinkedHashMap<>();
        result.put("service", "ss12-bai04-backend");
        for (String header : List.of("Host", "X-Real-IP", "X-Forwarded-For", "X-Forwarded-Proto")) {
            String value = request.getHeader(header);
            result.put(header, value == null ? "" : value.substring(0, Math.min(128, value.length())));
        }
        return result;
    }
}
