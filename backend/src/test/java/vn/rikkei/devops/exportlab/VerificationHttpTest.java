package vn.rikkei.devops.exportlab;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class VerificationHttpTest {
    @Autowired MockMvc mvc;

    @Test void healthIdentity() throws Exception {
        mvc.perform(get("/api/health")).andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.service").value("ss12-bai04-backend"));
    }

    @Test void syntheticProducts() throws Exception {
        mvc.perform(get("/api/products")).andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(2))
                .andExpect(jsonPath("$[0].id").value(1));
    }

    @Test void safeForwardedHeaderObservation() throws Exception {
        mvc.perform(get("/api/verification/request-info")
                .header("X-Forwarded-Proto", "http").header("Authorization", "synthetic-not-a-token"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.['X-Forwarded-Proto']").value("http"))
                .andExpect(jsonPath("$.Authorization").doesNotExist());
    }
}
