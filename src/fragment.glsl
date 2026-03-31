#extension GL_EXT_draw_buffers : require
precision highp float;
uniform float t;
uniform vec2 resolution;
uniform sampler2D backBuffer0;
uniform sampler2D backBuffer1;
uniform sampler2D paintTexture;
uniform vec2 point;
uniform vec2 prevPoint;
uniform float force;
uniform float value;

varying vec2 uv;

// clang-format off
// clang-format on

float Scale = 1.0;

void init(vec2 resolution)
{
    float d = max(resolution.x, resolution.y);
    Scale = ceil(d / 1024.0);
}

// NCA_RULE_START
void nca_rule(vec4 s_lo, vec4 s_hi, vec4 p0_lo, vec4 p0_hi, vec4 p1_lo, vec4 p1_hi, vec4 p2_lo, vec4 p2_hi, vec4 p3_lo, vec4 p3_hi, vec4 p4_lo, vec4 p4_hi, vec4 p5_lo, vec4 p5_hi,
              out vec4 d_lo, out vec4 d_hi)
{
    float ctrl = s_lo.g;
    vec4 cf_a = vec4(sin(ctrl * 1.0 * 3.14159), cos(ctrl * 1.0 * 3.14159), sin(ctrl * 2.0 * 3.14159), cos(ctrl * 2.0 * 3.14159));
    vec4 cf_b = vec4(sin(ctrl * 4.0 * 3.14159), cos(ctrl * 4.0 * 3.14159), sin(ctrl * 8.0 * 3.14159), cos(ctrl * 8.0 * 3.14159));
    vec4 m_s_lo = s_lo * ctrl;
    vec4 m_s_hi = s_hi * ctrl;
    vec4 m_p0_lo = p0_lo * ctrl;
    vec4 m_p0_hi = p0_hi * ctrl;
    vec4 m_p1_lo = p1_lo * ctrl;
    vec4 m_p1_hi = p1_hi * ctrl;
    vec4 m_p2_lo = p2_lo * ctrl;
    vec4 m_p2_hi = p2_hi * ctrl;
    vec4 m_p3_lo = p3_lo * ctrl;
    vec4 m_p3_hi = p3_hi * ctrl;
    vec4 m_p4_lo = p4_lo * ctrl;
    vec4 m_p4_hi = p4_hi * ctrl;
    vec4 m_p5_lo = p5_lo * ctrl;
    vec4 m_p5_hi = p5_hi * ctrl;
    d_lo = 1e-03 * (vec4(0,-1,-53,21) +
        mat4(-397,-1,12,-79,-17,0,18,-17,31,1,-243,19,49,-1,77,-307) * s_lo +
        mat4(15,0,56,23,1,1,-105,41,-2,0,2,67,-59,-2,-31,52) * s_hi +
        mat4(4,1,-16,3,-2,1,-1,1,-13,-1,82,-8,23,-1,15,70) * p0_lo +
        mat4(-43,-2,13,5,37,1,-13,16,4,0,-10,2,-29,-1,-21,9) * p0_hi +
        mat4(2,0,-11,13,1,1,-1,-1,-33,2,12,-20,-5,0,-3,-28) * p1_lo +
        mat4(-27,2,12,-17,30,1,9,4,25,0,7,-4,11,-1,0,-1) * p1_hi +
        mat4(-2,1,-3,-3,-1,-2,0,0,28,-1,28,-3,-7,0,4,-5) * p2_lo +
        mat4(17,-1,17,10,7,0,26,-12,4,-1,27,-6,41,1,14,-4) * p2_hi +
        mat4(14,2,-10,19,0,1,-1,-1,-47,0,-15,-14,-18,0,-11,-24) * p3_lo +
        mat4(-30,-1,0,-6,18,0,-5,4,25,-1,-2,-11,-3,1,-16,2) * p3_hi +
        mat4(-2,-1,-9,6,1,2,-1,-1,-2,0,26,-19,-9,-1,3,-10) * p4_lo +
        mat4(-10,-1,14,-12,29,1,24,-4,33,-1,14,-6,49,0,10,-15) * p4_hi +
        mat4(0,-1,40,-16,0,2,1,0,47,-1,-22,-12,-22,0,-2,-36) * p5_lo +
        mat4(20,-1,-19,32,-43,0,-3,17,-25,0,-4,-16,-38,1,9,-25) * p5_hi +
        mat4(3,0,141,-27,-1,0,-29,6,38,-1,-45,-47,38,-1,5,68) * abs(s_lo) +
        mat4(-34,-2,113,69,69,1,56,-128,-19,0,19,57,-45,1,34,-108) * abs(s_hi) +
        mat4(3,1,-2,11,3,1,1,-2,-30,0,18,-9,-22,-1,10,12) * abs(p0_lo) +
        mat4(5,0,-6,-3,29,0,3,-11,33,1,4,-13,17,0,-17,-24) * abs(p0_hi) +
        mat4(-2,0,-3,-1,1,1,2,1,-2,0,7,30,63,-1,-6,4) * abs(p1_lo) +
        mat4(-44,-1,19,-41,2,0,12,38,-54,-2,-14,-7,-52,1,19,13) * abs(p1_hi) +
        mat4(-40,-1,-8,-8,0,0,1,0,49,-1,4,-15,12,-1,-15,-4) * abs(p2_lo) +
        mat4(19,1,-8,-16,11,1,-18,36,-36,1,21,2,3,-1,22,5) * abs(p2_hi) +
        mat4(2,-1,-5,6,-1,0,-1,1,32,-2,26,-38,23,-1,-3,-7) * abs(p3_lo) +
        mat4(10,-2,4,-11,19,0,7,31,-50,1,21,-23,-25,1,-19,4) * abs(p3_hi) +
        mat4(-4,1,-9,-4,1,0,0,-1,5,0,-30,-11,37,-2,23,34) * abs(p4_lo) +
        mat4(-12,0,-5,-13,-20,0,-34,15,-46,-2,0,9,-1,-2,17,-10) * abs(p4_hi) +
        mat4(10,0,1,-1,1,0,0,0,-6,3,12,3,3,0,8,19) * abs(p5_lo) +
        mat4(-31,-1,-9,29,3,-2,10,5,-8,1,-7,23,-31,-1,-11,-1) * abs(p5_hi) +
        mat4(-38,-1,-12,-38,3,-2,-14,-9,-63,1,0,13,33,0,-53,14) * m_s_lo +
        mat4(-39,0,51,35,4,0,-34,-30,-42,0,-62,0,34,1,41,-3) * m_s_hi +
        mat4(-10,1,0,1,1,0,0,-1,18,1,-9,3,-24,1,-7,12) * m_p0_lo +
        mat4(-61,-1,-10,-8,-7,0,-4,-8,21,0,6,6,-13,-1,-10,2) * m_p0_hi +
        mat4(-1,0,-7,20,2,1,0,-1,9,0,11,-3,7,0,4,-2) * m_p1_lo +
        mat4(12,1,11,-8,12,1,6,3,8,0,19,-12,4,-1,-8,5) * m_p1_hi +
        mat4(22,0,-1,-6,-1,-1,0,1,3,-1,-22,-10,11,0,3,-3) * m_p2_lo +
        mat4(-11,1,-17,-9,40,-1,-9,5,-5,1,-2,0,-69,-1,2,-35) * m_p2_hi +
        mat4(-11,1,6,4,0,0,1,0,17,1,15,6,1,0,0,15) * m_p3_lo +
        mat4(10,0,25,-5,1,1,-3,7,0,0,16,6,31,-1,-2,23) * m_p3_hi +
        mat4(21,0,-4,10,0,0,-1,-1,3,1,-6,-10,18,-2,-2,-16) * m_p4_lo +
        mat4(16,0,5,-17,30,-1,1,11,13,-1,15,-7,-33,-1,-5,-16) * m_p4_hi +
        mat4(32,1,-42,-8,0,0,2,0,-25,1,14,16,-9,-3,-2,26) * m_p5_lo +
        mat4(-45,-1,-3,-25,-24,1,-9,-6,-8,1,-3,12,12,-1,-12,25) * m_p5_hi +
        mat4(39,1,-13,-6,17,-1,-40,28,-20,-1,13,-5,17,1,7,-50) * cf_a +
        mat4(-15,0,57,35,147,2,7,0,58,-2,-32,13,0,0,53,-21) * cf_b);
    d_hi = 1e-03 * (vec4(5,-40,21,-6) +
        mat4(-56,-18,-44,49,-48,-20,-12,71,-15,40,-46,14,25,-68,-33,-56) * s_lo +
        mat4(-226,32,-27,-18,-24,-273,60,12,6,-73,-294,-55,-57,39,53,-225) * s_hi +
        mat4(-12,13,-2,4,1,-1,0,0,1,1,-7,22,1,-4,5,-4) * p0_lo +
        mat4(75,0,-1,7,4,70,15,5,7,-16,74,10,-12,15,13,87) * p0_hi +
        mat4(-6,3,14,9,0,-1,-2,0,12,10,8,17,-2,-11,0,19) * p1_lo +
        mat4(-4,13,-9,-3,-11,9,-15,2,-5,-1,3,-6,6,-4,-14,-22) * p1_hi +
        mat4(1,-7,5,3,0,0,1,0,-5,3,2,8,9,11,1,3) * p2_lo +
        mat4(-2,-26,4,12,-12,-9,-15,-14,4,-1,-10,14,8,-22,8,19) * p2_hi +
        mat4(2,7,6,-10,0,0,1,-1,14,8,7,15,-16,-15,2,8) * p3_lo +
        mat4(6,23,-14,-13,-9,7,-7,6,-11,-5,10,-10,-1,4,-13,-28) * p3_hi +
        mat4(-14,-11,12,6,0,1,0,1,13,4,4,13,-2,3,1,17) * p4_lo +
        mat4(2,-4,-8,11,-15,-8,-22,-6,-6,2,-7,6,10,-23,-6,-7) * p4_hi +
        mat4(43,-20,-25,-21,0,0,1,-1,-15,15,6,11,-15,22,22,-1) * p5_lo +
        mat4(-23,2,4,23,9,2,11,-3,0,1,-18,12,22,15,13,-19) * p5_hi +
        mat4(-108,99,-58,108,22,-32,-2,2,-6,91,32,94,-20,-3,-55,-15) * abs(s_lo) +
        mat4(44,-109,-94,-13,48,-180,-123,-54,-51,-8,123,-10,73,-10,65,-121) * abs(s_hi) +
        mat4(0,-4,15,-11,1,0,2,0,-11,3,-5,-9,-3,0,23,-20) * abs(p0_lo) +
        mat4(16,-21,-12,-3,1,14,5,-2,16,-5,-17,18,0,-28,-4,14) * abs(p0_hi) +
        mat4(11,14,-12,-14,-1,0,-1,1,-8,-25,-4,6,-5,-4,-1,-7) * abs(p1_lo) +
        mat4(-42,81,-9,2,-36,13,11,48,-2,-10,43,-24,-1,11,2,0) * abs(p1_hi) +
        mat4(25,0,15,-11,1,0,-1,0,-13,22,-24,12,-21,-1,-40,-15) * abs(p2_lo) +
        mat4(0,20,-3,17,-13,35,-14,23,-2,14,39,-10,30,-2,-10,-3) * abs(p2_hi) +
        mat4(-10,5,-9,-11,1,1,-1,2,20,-18,-20,1,12,-25,-12,-4) * abs(p3_lo) +
        mat4(12,2,20,0,-8,5,-11,12,26,-34,18,-10,-1,-9,-2,1) * abs(p3_hi) +
        mat4(-2,13,-35,13,-1,0,-1,0,-7,5,43,-18,5,-26,-45,1) * abs(p4_lo) +
        mat4(-27,13,-37,3,13,8,5,-13,19,34,5,7,7,-16,3,-14) * abs(p4_hi) +
        mat4(-3,16,-22,30,1,-1,0,-1,-16,0,-26,-6,-5,11,-19,-4) * abs(p5_lo) +
        mat4(-10,24,11,9,-6,-3,6,1,-32,5,-3,16,-12,10,-6,2) * abs(p5_hi) +
        mat4(79,73,43,34,30,-22,-5,-2,-102,-8,94,-31,-45,14,57,1) * m_s_lo +
        mat4(-17,12,4,46,4,13,6,-76,-28,21,-1,45,-2,17,-14,0) * m_s_hi +
        mat4(20,15,-4,10,2,0,1,1,-22,32,20,6,-11,-12,7,0) * m_p0_lo +
        mat4(-4,4,13,2,-1,18,1,8,-20,15,7,20,-13,8,-10,-1) * m_p0_hi +
        mat4(3,5,-9,-12,0,1,0,-1,7,3,-2,16,2,6,-20,24) * m_p1_lo +
        mat4(3,27,2,13,-11,7,-5,-5,-7,-2,0,-7,14,-16,-1,19) * m_p1_hi +
        mat4(-11,-8,5,2,0,2,2,-1,-2,4,6,-2,6,27,-14,-4) * m_p2_lo +
        mat4(-25,0,27,8,-14,-12,-12,-14,5,19,29,-1,-6,16,0,-12) * m_p2_hi +
        mat4(3,-4,-10,-4,1,0,0,-2,7,-1,-5,11,1,-1,-14,24) * m_p3_lo +
        mat4(14,26,-5,14,4,18,-1,1,0,-1,-13,-4,14,-23,-11,23) * m_p3_hi +
        mat4(-3,1,-2,-7,1,-1,0,0,-2,4,6,14,1,25,-21,20) * m_p4_lo +
        mat4(-7,15,17,19,-27,20,-15,-22,-8,4,14,-5,3,3,4,14) * m_p4_hi +
        mat4(-9,23,3,-9,1,1,-2,-2,-24,-10,-8,-4,-22,11,-7,5) * m_p5_lo +
        mat4(5,22,14,-2,-2,16,5,-10,-1,-5,0,-19,-18,-5,-13,-1) * m_p5_hi +
        mat4(41,-6,21,-14,-23,-8,37,-13,-11,16,3,39,1,24,58,-39) * cf_a +
        mat4(-63,-13,14,1,42,18,-18,-18,94,26,19,-80,-4,40,-21,6) * cf_b);
}
// NCA_RULE_END

vec4 hash43(vec3 p)
{
    vec4 p4 = fract(vec4(p.xyzx) * vec4(.1031, .1030, .0973, .1099));
    p4 += dot(p4, p4.wzxy + 33.33);
    return fract((p4.xxyz + p4.yzzw) * p4.zywx);
}

vec4 R0(float x, float y) { return texture2D(backBuffer0, vec2(x, y)); }
vec4 R1(float x, float y) { return texture2D(backBuffer1, vec2(x, y)); }

float wrap(float x, float a, float b)
{
    return x;
    return mod(x - a, b - a) + a;
}

#define PI 3.14159265359

float sdSegment(in vec2 p, in vec2 a, in vec2 b, in float R)
{
    float h = min(1.0, max(0.0, dot(p - a, b - a) / dot(b - a, b - a)));
    return length(p - a - (b - a) * h) - R;
}
void main()
{

    float aspectRatio = resolution.x / resolution.y;
    vec2 pixel = vec2(1.0) / resolution;
    vec2 scale = vec2(aspectRatio, 1.0);
    vec2 vUv = uv * 0.5 + vec2(0.5);

    init(resolution);
    vec2 fragCoord = (uv * 0.5 + vec2(0.5)) * resolution;
    vec2 iResolution = resolution;
    vec2 dp = 1.0 / iResolution.xy;
    vec2 pos = (uv * 0.5 + vec2(0.5));
    vec4 paint = texture2D(paintTexture, vec2(vUv.x, 1.0 - vUv.y));

    const float tileSize = 212.0;

    vec2 sz = 1.0 / vec2(Scale);
    float x = pos.x, y = pos.y;
    vec2 lo = dp * floor(fragCoord / tileSize) * tileSize;
    vec2 hi = min(lo + tileSize * dp, sz);
    float l = wrap(x - dp.x, lo.x, hi.x), r = wrap(x + dp.x, lo.x, hi.x);
    float u = wrap(y - dp.y, lo.y, hi.y), d = wrap(y + dp.y, lo.y, hi.y);

    // Read center from both textures
    vec4 s_lo = R0(x, y);
    vec4 s_hi = R1(x, y);

    // Determine species and set control channel BEFORE perception
    vec4 d_lo, d_hi;
    float ri = (paint.r * 255.) - 0.05;
    float species = (2.0 * floor(ri) + 1.0 - 8.0) / 8.0;  // centered for 8 species
    if (ri >= 0.0) {
        s_lo.g = species;  // set control channel before perception computation
    }

    // Read all 8 neighbors from both textures (16 reads)
    vec4 nlu_lo = R0(l, u), nlu_hi = R1(l, u);
    vec4 nxu_lo = R0(x, u), nxu_hi = R1(x, u);
    vec4 nru_lo = R0(r, u), nru_hi = R1(r, u);
    vec4 nly_lo = R0(l, y), nly_hi = R1(l, y);
    vec4 nry_lo = R0(r, y), nry_hi = R1(r, y);
    vec4 nld_lo = R0(l, d), nld_hi = R1(l, d);
    vec4 nxd_lo = R0(x, d), nxd_hi = R1(x, d);
    vec4 nrd_lo = R0(r, d), nrd_hi = R1(r, d);

    // 6-filter perception bank (applied to both lo and hi channel halves)
    vec4 p0_lo = nlu_lo + 2.*nxu_lo + nru_lo + 2.*nly_lo - 12.*s_lo + 2.*nry_lo + nld_lo + 2.*nxd_lo + nrd_lo;
    vec4 p0_hi = nlu_hi + 2.*nxu_hi + nru_hi + 2.*nly_hi - 12.*s_hi + 2.*nry_hi + nld_hi + 2.*nxd_hi + nrd_hi;
    vec4 p1_lo = -nlu_lo + nru_lo - 2.*nly_lo + 2.*nry_lo - nld_lo + nrd_lo;
    vec4 p1_hi = -nlu_hi + nru_hi - 2.*nly_hi + 2.*nry_hi - nld_hi + nrd_hi;
    vec4 p2_lo = -nlu_lo - 2.*nxu_lo - nru_lo + nld_lo + 2.*nxd_lo + nrd_lo;
    vec4 p2_hi = -nlu_hi - 2.*nxu_hi - nru_hi + nld_hi + 2.*nxd_hi + nrd_hi;
    vec4 p3_lo = nxu_lo + 2.*nru_lo - nly_lo + nry_lo - 2.*nld_lo - nxd_lo;
    vec4 p3_hi = nxu_hi + 2.*nru_hi - nly_hi + nry_hi - 2.*nld_hi - nxd_hi;
    vec4 p4_lo = -2.*nlu_lo - nxu_lo - nly_lo + nry_lo + nxd_lo + 2.*nrd_lo;
    vec4 p4_hi = -2.*nlu_hi - nxu_hi - nly_hi + nry_hi + nxd_hi + 2.*nrd_hi;
    vec4 p5_lo = nxu_lo + nly_lo - 4.*s_lo + nry_lo + nxd_lo;
    vec4 p5_hi = nxu_hi + nly_hi - 4.*s_hi + nry_hi + nxd_hi;

    if (ri < 0.0) {
        d_lo = vec4(-s_lo * .01) + (hash43(vec3(fragCoord, t)) - 0.5) * 0.05;
        d_hi = vec4(-s_hi * .01) + (hash43(vec3(fragCoord + vec2(1000.0), t)) - 0.5) * 0.05;
    } else {
        nca_rule(s_lo, s_hi,
                 p0_lo, p0_hi, p1_lo, p1_hi,
                 p2_lo, p2_hi, p3_lo, p3_hi,
                 p4_lo, p4_hi, p5_lo, p5_hi,
                 d_lo, d_hi);
        d_lo.g = 0.0;  // mask control channel delta
    }

    vec4 ncao_lo = clamp(s_lo + d_lo, -3.0, 3.0);
    vec4 ncao_hi = clamp(s_hi + d_hi, -3.0, 3.0);
    if (ri >= 0.0) {
        ncao_lo.g = species;  // force control channel
    }

    vec2 npos = vUv - point.xy;
    npos.x *= aspectRatio;
    float seg = sdSegment(vUv * scale, point.xy * scale, prevPoint.xy * scale,
        0.05 * (.15));
    seg = 1.0 - (25. * seg);
    seg = max(0., seg);
    vec3 base = clamp(texture2D(backBuffer0, vUv).xyz, 0., 1.0);
    float n = 0.8;
    float fill = seg;

    gl_FragData[0] = vec4(base + fill * value, 1.0);
    gl_FragData[1] = vec4(0.0);
    if (value > 0.5) {
        if (t == 0. || (fill * value) > 0.05) {
            gl_FragData[0] = hash43(vec3(fragCoord, t)) - 0.5;
            gl_FragData[1] = hash43(vec3(fragCoord + vec2(1000.0), t)) - 0.5;
        } else {
            gl_FragData[0] = texture2D(backBuffer0, vUv);
            gl_FragData[1] = texture2D(backBuffer1, vUv);
        }
    } else {
        gl_FragData[0] = ncao_lo;
        gl_FragData[1] = ncao_hi;
        if (s_lo == vec4(0, 0, 0, 0)) {
            gl_FragData[0] = hash43(vec3(fragCoord, t)) - 0.5;
            gl_FragData[1] = hash43(vec3(fragCoord + vec2(1000.0), t)) - 0.5;
        }
    }
}
