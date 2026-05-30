import { StatusBar } from 'expo-status-bar';
import {
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  Pressable,
} from 'react-native';

export default function App() {
  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar style="light" />
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.header}>
          <Text style={styles.logo}>TMT</Text>
          <Pressable style={styles.headerBtn}>
            <Text style={styles.headerBtnText}>Get Started</Text>
          </Pressable>
        </View>

        <View style={styles.hero}>
          <Text style={styles.eyebrow}>Track My Tax</Text>
          <Text style={styles.title}>Transparent public funding, verified.</Text>
          <Text style={styles.lead}>
            Track tax credits, on-chain allocations, and forensic project checks in a
            single mobile dashboard.
          </Text>
          <View style={styles.heroActions}>
            <Pressable style={styles.ctaBtn}>
              <Text style={styles.ctaText}>Explore Services</Text>
            </Pressable>
            <Pressable style={styles.ghostBtn}>
              <Text style={styles.ghostText}>View Analysis</Text>
            </Pressable>
          </View>
        </View>

        <View style={styles.metricsRow}>
          <View style={styles.metricCard}>
            <Text style={styles.metricValue}>98%</Text>
            <Text style={styles.metricLabel}>Verification success</Text>
          </View>
          <View style={styles.metricCard}>
            <Text style={styles.metricValue}>2.4x</Text>
            <Text style={styles.metricLabel}>Faster audits</Text>
          </View>
          <View style={styles.metricCard}>
            <Text style={styles.metricValue}>24/7</Text>
            <Text style={styles.metricLabel}>Transparency</Text>
          </View>
        </View>

        <SectionTitle title="Core capabilities" subtitle="Measure every phase." />
        <View style={styles.cardGrid}>
          <FeatureCard title="Citizen Credits" text="Mint and allocate credits." />
          <FeatureCard title="Escrow Guardrails" text="Funds release after proof." />
          <FeatureCard title="Forensic Proof" text="GPS + visual validation." />
          <FeatureCard title="Impact Analytics" text="Track public value." />
        </View>

        <SectionTitle title="Project gallery" subtitle="Outcome snapshots." />
        <View style={styles.cardGrid}>
          <GalleryCard tag="Verified" title="Solar Lab Retrofit" note="Released in 7 days." />
          <GalleryCard tag="In Review" title="Network Upgrade" note="Evidence pending." />
          <GalleryCard tag="Live" title="Community Health Hub" note="Proof upload active." />
        </View>

        <SectionTitle title="Live App" subtitle="Connect and run workflow." />
        <View style={styles.liveCard}>
          <Text style={styles.fieldLabel}>Wallet address</Text>
          <TextInput style={styles.input} placeholder="0x..." placeholderTextColor="#7f92a8" />
          <View style={styles.inlineRow}>
            <Text style={styles.muted}>Citizen Credits: --</Text>
            <Pressable style={styles.ctaBtnSmall}>
              <Text style={styles.ctaText}>Load Wallet</Text>
            </Pressable>
          </View>
          <Text style={styles.fieldLabel}>Amount to pay (PKR)</Text>
          <TextInput
            style={styles.input}
            placeholder="500"
            placeholderTextColor="#7f92a8"
            keyboardType="numeric"
          />
          <Pressable style={styles.ghostBtn}>
            <Text style={styles.ghostText}>Pay & Mint Credits</Text>
          </Pressable>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

function SectionTitle({ title, subtitle }) {
  return (
    <View style={styles.sectionTitle}>
      <Text style={styles.sectionHeading}>{title}</Text>
      <Text style={styles.sectionSub}>{subtitle}</Text>
    </View>
  );
}

function FeatureCard({ title, text }) {
  return (
    <View style={styles.featureCard}>
      <Text style={styles.featureTitle}>{title}</Text>
      <Text style={styles.featureText}>{text}</Text>
    </View>
  );
}

function GalleryCard({ tag, title, note }) {
  return (
    <View style={styles.galleryCard}>
      <Text style={styles.tag}>{tag}</Text>
      <Text style={styles.featureTitle}>{title}</Text>
      <Text style={styles.featureText}>{note}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#0b1016',
  },
  container: {
    padding: 20,
    paddingBottom: 40,
    gap: 18,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  logo: {
    color: '#e7eef9',
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: 1,
  },
  headerBtn: {
    backgroundColor: '#56f3c6',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
  },
  headerBtnText: {
    color: '#071018',
    fontWeight: '700',
    fontSize: 12,
  },
  hero: {
    backgroundColor: '#0f1724',
    borderRadius: 20,
    padding: 18,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.12)',
  },
  eyebrow: {
    color: '#56f3c6',
    textTransform: 'uppercase',
    fontSize: 11,
    letterSpacing: 2,
    marginBottom: 8,
  },
  title: {
    color: '#e7eef9',
    fontSize: 22,
    fontWeight: '700',
  },
  lead: {
    color: '#9cb0c9',
    marginTop: 8,
    lineHeight: 20,
  },
  heroActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 16,
  },
  ctaBtn: {
    backgroundColor: '#56f3c6',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 20,
  },
  ctaBtnSmall: {
    backgroundColor: '#56f3c6',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 18,
  },
  ctaText: {
    color: '#071018',
    fontWeight: '700',
    fontSize: 12,
  },
  ghostBtn: {
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.2)',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 20,
  },
  ghostText: {
    color: '#e7eef9',
    fontWeight: '600',
    fontSize: 12,
  },
  metricsRow: {
    flexDirection: 'row',
    gap: 10,
  },
  metricCard: {
    flex: 1,
    backgroundColor: '#0f1724',
    borderRadius: 16,
    padding: 12,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.12)',
  },
  metricValue: {
    color: '#e7eef9',
    fontSize: 18,
    fontWeight: '700',
  },
  metricLabel: {
    color: '#9cb0c9',
    fontSize: 11,
    marginTop: 4,
  },
  sectionTitle: {
    marginTop: 6,
  },
  sectionHeading: {
    color: '#e7eef9',
    fontSize: 18,
    fontWeight: '700',
  },
  sectionSub: {
    color: '#9cb0c9',
    marginTop: 4,
  },
  cardGrid: {
    gap: 12,
  },
  featureCard: {
    backgroundColor: '#0f1724',
    borderRadius: 18,
    padding: 14,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.12)',
  },
  featureTitle: {
    color: '#e7eef9',
    fontWeight: '600',
    fontSize: 14,
  },
  featureText: {
    color: '#9cb0c9',
    marginTop: 6,
    fontSize: 12,
  },
  galleryCard: {
    backgroundColor: '#142330',
    borderRadius: 18,
    padding: 14,
    borderWidth: 1,
    borderColor: 'rgba(86,243,198,0.2)',
  },
  tag: {
    alignSelf: 'flex-start',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: 'rgba(86,243,198,0.2)',
    color: '#e7eef9',
    fontSize: 11,
    marginBottom: 6,
  },
  liveCard: {
    backgroundColor: '#0f1724',
    borderRadius: 18,
    padding: 16,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.12)',
    gap: 12,
  },
  fieldLabel: {
    color: '#9cb0c9',
    fontSize: 12,
  },
  input: {
    backgroundColor: '#0b1016',
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 10,
    color: '#e7eef9',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.12)',
  },
  inlineRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  muted: {
    color: '#9cb0c9',
    fontSize: 12,
  },
});
